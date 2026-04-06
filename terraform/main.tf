data "aws_region"          "current" {}
data "aws_caller_identity" "current" {}

locals {
  prefix     = lower(var.stack_name)
  account_id = data.aws_caller_identity.current.account_id
  region     = data.aws_region.current.id
}

# ============================================================================
# Container Image (ECR + automated build+push)
# ============================================================================

module "container_image" {
  source = "./modules/container-image"

  repository_name         = "${local.prefix}-agent"
  relative_image_src_path = "../agent"
  force_image_rebuild     = var.force_image_rebuild
  image_build_tool        = var.container_image_build_tool
}

# ============================================================================
# Cognito
# ============================================================================

module "cognito" {
  source         = "./modules/cognito"
  user_pool_name = "${local.prefix}-users"
}

# ============================================================================
# Guardrails
# ============================================================================

module "guardrail" {
  source         = "./modules/guardrails"
  guardrail_name = "${local.prefix}-guardrail"
}

# ============================================================================
# Storage — S3 (data + results) with hardening
# ============================================================================

resource "aws_s3_bucket" "data" {
  bucket_prefix = "${local.prefix}-data-"
}

resource "aws_s3_bucket_versioning" "data" {
  bucket = aws_s3_bucket.data.id
  versioning_configuration { status = "Enabled" }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "data" {
  bucket = aws_s3_bucket.data.id
  rule {
    apply_server_side_encryption_by_default { sse_algorithm = "AES256" }
  }
}

resource "aws_s3_bucket_public_access_block" "data" {
  bucket                  = aws_s3_bucket.data.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket" "results" {
  bucket_prefix = "${local.prefix}-results-"
}

resource "aws_s3_bucket_versioning" "results" {
  bucket = aws_s3_bucket.results.id
  versioning_configuration { status = "Enabled" }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "results" {
  bucket = aws_s3_bucket.results.id
  rule {
    apply_server_side_encryption_by_default { sse_algorithm = "AES256" }
  }
}

resource "aws_s3_bucket_public_access_block" "results" {
  bucket                  = aws_s3_bucket.results.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# ============================================================================
# DynamoDB — Employee profiles
# ============================================================================

resource "aws_dynamodb_table" "employees" {
  name         = "${local.prefix}-employees"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "employee_id"

  attribute {
    name = "employee_id"
    type = "S"
  }
}

# ============================================================================
# Knowledge Base — reuse existing KB (avoids IAM propagation timing issues)
# ============================================================================

locals {
  knowledge_base_arn = "arn:aws:bedrock:${local.region}:${local.account_id}:knowledge-base/${var.knowledge_base_id}"
}

# ============================================================================
# Lambda — HR Tools for Gateway (one Lambda per tool)
# ============================================================================

data "archive_file" "hr_tools" {
  type        = "zip"
  source_file = "${path.module}/../gateway-lambda/hr_tools_handler.py"
  output_path = "${path.module}/../gateway-lambda/hr_tools_handler.zip"
}

resource "aws_iam_role" "lambda" {
  name = "${local.prefix}-lambda"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "lambda.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy" "lambda" {
  name = "${local.prefix}-lambda-policy"
  role = aws_iam_role.lambda.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["dynamodb:GetItem", "dynamodb:Scan", "dynamodb:Query"]
        Resource = aws_dynamodb_table.employees.arn
      },
      {
        Effect   = "Allow"
        Action   = ["bedrock:Retrieve"]
        Resource = local.knowledge_base_arn
      },
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "arn:aws:logs:${local.region}:${local.account_id}:log-group:/aws/lambda/${local.prefix}-*"
      },
    ]
  })
}

locals {
  lambda_env = {
    EMPLOYEES_TABLE = aws_dynamodb_table.employees.name
    KB_ID           = var.knowledge_base_id
  }
  lambda_common = {
    role             = aws_iam_role.lambda.arn
    filename         = data.archive_file.hr_tools.output_path
    source_code_hash = data.archive_file.hr_tools.output_base64sha256
    runtime          = "python3.12"
    timeout          = 30
  }
}

resource "aws_lambda_function" "get_employee_profile" {
  function_name    = "${local.prefix}-get-employee-profile"
  role             = local.lambda_common.role
  filename         = local.lambda_common.filename
  source_code_hash = local.lambda_common.source_code_hash
  handler          = "hr_tools_handler.get_employee_profile"
  runtime          = local.lambda_common.runtime
  timeout          = local.lambda_common.timeout
  environment { variables = local.lambda_env }
}

resource "aws_lambda_function" "list_high_risk_employees" {
  function_name    = "${local.prefix}-list-high-risk"
  role             = local.lambda_common.role
  filename         = local.lambda_common.filename
  source_code_hash = local.lambda_common.source_code_hash
  handler          = "hr_tools_handler.list_high_risk_employees"
  runtime          = local.lambda_common.runtime
  timeout          = local.lambda_common.timeout
  environment { variables = local.lambda_env }
}

resource "aws_lambda_function" "get_department_summary" {
  function_name    = "${local.prefix}-get-dept-summary"
  role             = local.lambda_common.role
  filename         = local.lambda_common.filename
  source_code_hash = local.lambda_common.source_code_hash
  handler          = "hr_tools_handler.get_department_summary"
  runtime          = local.lambda_common.runtime
  timeout          = local.lambda_common.timeout
  environment { variables = local.lambda_env }
}

resource "aws_lambda_function" "search_hr_policies" {
  function_name    = "${local.prefix}-search-hr-policies"
  role             = local.lambda_common.role
  filename         = local.lambda_common.filename
  source_code_hash = local.lambda_common.source_code_hash
  handler          = "hr_tools_handler.search_hr_policies"
  runtime          = local.lambda_common.runtime
  timeout          = local.lambda_common.timeout
  environment { variables = local.lambda_env }
}

# ============================================================================
# AgentCore Gateway
# ============================================================================

resource "aws_iam_role" "gateway" {
  name = "${local.prefix}-gateway"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "bedrock-agentcore.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy" "gateway" {
  name = "${local.prefix}-gateway-policy"
  role = aws_iam_role.gateway.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["lambda:InvokeFunction"]
        Resource = [
          aws_lambda_function.get_employee_profile.arn,
          aws_lambda_function.list_high_risk_employees.arn,
          aws_lambda_function.get_department_summary.arn,
          aws_lambda_function.search_hr_policies.arn,
        ]
      },
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "arn:aws:logs:${local.region}:${local.account_id}:log-group:/aws/bedrock-agentcore/gateway*"
      },
    ]
  })
}

resource "aws_bedrockagentcore_gateway" "hr" {
  name        = "${local.prefix}-gateway"
  description = "HR Attrition Agent Gateway — exposes HR tools and KB as MCP"
  role_arn    = aws_iam_role.gateway.arn

  authorizer_type = "CUSTOM_JWT"
  authorizer_configuration {
    custom_jwt_authorizer {
      discovery_url   = module.cognito.user_pool_discovery_url
      allowed_clients = [module.cognito.user_pool_client_id]
      allowed_scopes  = ["hr-agent-api/gateway:invoke"]
    }
  }

  protocol_type = "MCP"
  protocol_configuration {
    mcp {
      supported_versions = ["2025-03-26", "2025-06-18"]
    }
  }

  depends_on = [aws_iam_role_policy.gateway]
}

resource "aws_bedrockagentcore_gateway_target" "get_employee_profile" {
  name               = "${local.prefix}-get-employee-profile"
  gateway_identifier = aws_bedrockagentcore_gateway.hr.gateway_id
  credential_provider_configuration {
    gateway_iam_role {}
  }
  target_configuration {
    mcp {
      lambda {
        lambda_arn = aws_lambda_function.get_employee_profile.arn
        tool_schema {
          inline_payload {
            name        = "get_employee_profile"
            description = "Get comprehensive employee profile from DynamoDB by employee ID (e.g. EMP0001)."
            input_schema {
              type = "object"
              property {
                name        = "employee_id"
                type        = "string"
                description = "Employee ID e.g. EMP0001"
                required    = true
              }
            }
          }
        }
      }
    }
  }
  depends_on = [aws_iam_role_policy.gateway]
}

resource "aws_bedrockagentcore_gateway_target" "list_high_risk_employees" {
  name               = "${local.prefix}-list-high-risk"
  gateway_identifier = aws_bedrockagentcore_gateway.hr.gateway_id
  credential_provider_configuration {
    gateway_iam_role {}
  }
  target_configuration {
    mcp {
      lambda {
        lambda_arn = aws_lambda_function.list_high_risk_employees.arn
        tool_schema {
          inline_payload {
            name        = "list_high_risk_employees"
            description = "List employees with Attrition=Yes. Use to find department hotspots."
            input_schema {
              type = "object"
              property {
                name        = "limit"
                type        = "string"
                description = "Max number of employees to return (default 10)"
                required    = false
              }
            }
          }
        }
      }
    }
  }
  depends_on = [aws_iam_role_policy.gateway]
}

resource "aws_bedrockagentcore_gateway_target" "get_department_summary" {
  name               = "${local.prefix}-get-dept-summary"
  gateway_identifier = aws_bedrockagentcore_gateway.hr.gateway_id
  credential_provider_configuration {
    gateway_iam_role {}
  }
  target_configuration {
    mcp {
      lambda {
        lambda_arn = aws_lambda_function.get_department_summary.arn
        tool_schema {
          inline_payload {
            name        = "get_department_summary"
            description = "Get attrition statistics for a department: Sales, Research & Development, or Human Resources."
            input_schema {
              type = "object"
              property {
                name        = "department"
                type        = "string"
                description = "Department name"
                required    = true
              }
            }
          }
        }
      }
    }
  }
  depends_on = [aws_iam_role_policy.gateway]
}

resource "aws_bedrockagentcore_gateway_target" "search_hr_policies" {
  name               = "${local.prefix}-search-hr-policies"
  gateway_identifier = aws_bedrockagentcore_gateway.hr.gateway_id
  credential_provider_configuration {
    gateway_iam_role {}
  }
  target_configuration {
    mcp {
      lambda {
        lambda_arn = aws_lambda_function.search_hr_policies.arn
        tool_schema {
          inline_payload {
            name        = "search_hr_policies"
            description = "Search the HR Policy Manual for counter-offer policy, retention bonuses, PIP process, compensation review, exit interviews."
            input_schema {
              type = "object"
              property {
                name        = "query"
                type        = "string"
                description = "Natural language policy question"
                required    = true
              }
            }
          }
        }
      }
    }
  }
  depends_on = [aws_iam_role_policy.gateway]
}

# ============================================================================
# AgentCore Memory
# ============================================================================

resource "aws_bedrockagentcore_memory" "hr" {
  name                  = "${replace(local.prefix, "-", "_")}_memory"
  description           = "HR Attrition Agent memory — stores HR session context and interventions"
  event_expiry_duration = 30
}

# ============================================================================
# Secrets (KMS-encrypted, with rotation)
# ============================================================================

module "secrets" {
  source                = "./modules/secrets"
  cognito_client_secret = module.cognito.client_secret
  depends_on            = [module.cognito]
}

# ============================================================================
# SSM Parameters (KMS-encrypted — runtime reads config from here)
# ============================================================================

module "parameters" {
  source = "./modules/parameters"

  memory_id         = aws_bedrockagentcore_memory.hr.id
  gateway_url       = aws_bedrockagentcore_gateway.hr.gateway_url
  knowledge_base_id = var.knowledge_base_id
  cognito_client_id = module.cognito.user_pool_client_id
  cognito_token_url = module.cognito.oauth_token_url
  guardrail_id      = module.guardrail.guardrail_id
  data_bucket       = aws_s3_bucket.data.bucket
  results_bucket    = aws_s3_bucket.results.bucket

  depends_on = [
    aws_bedrockagentcore_memory.hr,
    aws_bedrockagentcore_gateway.hr,
    module.cognito,
    module.guardrail,
  ]
}

# ============================================================================
# AgentCore Runtime IAM Role
# ============================================================================

module "runtime_role" {
  source = "./modules/agentcore-iam-role"

  role_name              = "${local.prefix}-runtime"
  memory_arn             = aws_bedrockagentcore_memory.hr.arn
  ecr_repository_arn     = module.container_image.ecr_repository_arn
  knowledge_base_id      = var.knowledge_base_id
  guardrail_id           = module.guardrail.guardrail_id
  dynamodb_table_arn     = aws_dynamodb_table.employees.arn
  secrets_manager_arns   = [module.secrets.cognito_client_secret_arn]
  secrets_kms_key_arn    = module.secrets.kms_key_arn
  parameters_kms_key_arn = module.parameters.kms_key_arn
  s3_bucket_arns = [
    aws_s3_bucket.data.arn,
    "${aws_s3_bucket.data.arn}/*",
    aws_s3_bucket.results.arn,
    "${aws_s3_bucket.results.arn}/*",
  ]

  depends_on = [module.secrets, module.parameters]
}

# ============================================================================
# AgentCore Runtime
# ============================================================================

resource "aws_bedrockagentcore_agent_runtime" "hr" {
  agent_runtime_name = "${replace(local.prefix, "-", "_")}_agent"
  description        = "HR Attrition Strategist Agent"
  role_arn           = module.runtime_role.role_arn

  authorizer_configuration {
    custom_jwt_authorizer {
      discovery_url   = module.cognito.user_pool_discovery_url
      allowed_clients = [module.cognito.user_pool_client_id]
      allowed_scopes  = ["hr-agent-api/runtime:invoke"]
    }
  }

  agent_runtime_artifact {
    container_configuration {
      container_uri = module.container_image.ecr_image_uri
    }
  }

  network_configuration {
    network_mode = "PUBLIC"
  }

  # Runtime reads all config from SSM at startup — only region needed here
  environment_variables = {
    AWS_REGION = local.region
  }

  depends_on = [
    module.runtime_role,
    aws_bedrockagentcore_memory.hr,
    aws_bedrockagentcore_gateway.hr,
  ]
}

# Standalone — depends on runtime, no cycle since parameters module doesn't feed back into runtime
resource "aws_ssm_parameter" "agent_runtime_arn" {
  name   = "/hr-agent/agent_runtime_arn"
  type   = "SecureString"
  value  = aws_bedrockagentcore_agent_runtime.hr.agent_runtime_arn
  key_id = module.parameters.kms_key_arn
}

# ============================================================================
# Data Initialization (one-time)
# ============================================================================

resource "terraform_data" "init_data" {
  count = var.enable_data_init ? 1 : 0

  triggers_replace = [
    aws_dynamodb_table.employees.id,
    aws_s3_bucket.data.id,
  ]

  provisioner "local-exec" {
    command = "python3 ${path.module}/../scripts/init-hr-data.py"
    environment = {
      AWS_REGION      = local.region
      DATA_BUCKET     = aws_s3_bucket.data.bucket
      RESULTS_BUCKET  = aws_s3_bucket.results.bucket
      EMPLOYEES_TABLE = aws_dynamodb_table.employees.name
    }
  }

  depends_on = [aws_dynamodb_table.employees, aws_s3_bucket.data]
}
