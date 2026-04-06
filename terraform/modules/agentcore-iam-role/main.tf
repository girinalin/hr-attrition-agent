data "aws_region" "current" {}
data "aws_caller_identity" "current" {}

resource "aws_iam_role" "runtime" {
  name = var.role_name

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid    = "AssumeRolePolicy"
      Effect = "Allow"
      Principal = { Service = "bedrock-agentcore.amazonaws.com" }
      Action = "sts:AssumeRole"
      Condition = {
        StringEquals = {
          "aws:SourceAccount" = data.aws_caller_identity.current.account_id
        }
        ArnLike = {
          "aws:SourceArn" = "arn:aws:bedrock-agentcore:${data.aws_region.current.id}:${data.aws_caller_identity.current.account_id}:*"
        }
      }
    }]
  })
}

resource "aws_iam_policy" "bedrock" {
  name = "${var.role_name}-bedrock"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid    = "BedrockModels"
      Effect = "Allow"
      Action = ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"]
      Resource = [
        "arn:aws:bedrock:${data.aws_region.current.id}::foundation-model/amazon.*",
        "arn:aws:bedrock:${data.aws_region.current.id}::foundation-model/anthropic.*",
      ]
    }]
  })
}

resource "aws_iam_policy" "ecr" {
  name = "${var.role_name}-ecr"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid      = "ECRImages"
        Effect   = "Allow"
        Action   = ["ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer"]
        Resource = [var.ecr_repository_arn]
      },
      {
        Sid      = "ECRToken"
        Effect   = "Allow"
        Action   = ["ecr:GetAuthorizationToken"]
        Resource = "*" # tfsec:ignore:aws-iam-no-policy-wildcards — required, no resource scope supported
      },
    ]
  })
}

resource "aws_iam_policy" "logging" {
  name = "${var.role_name}-logging"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogGroup", "logs:DescribeLogGroups"]
        Resource = "arn:aws:logs:${data.aws_region.current.id}:${data.aws_caller_identity.current.account_id}:log-group:*"
      },
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents", "logs:DescribeLogStreams"]
        Resource = "arn:aws:logs:${data.aws_region.current.id}:${data.aws_caller_identity.current.account_id}:log-group:/aws/bedrock-agentcore/runtimes/*:log-stream:*"
      },
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "arn:aws:logs:*:*:log-group:/aws/bedrock-agentcore/code-interpreter*"
      },
    ]
  })
}

resource "aws_iam_policy" "monitoring" {
  name = "${var.role_name}-monitoring"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["xray:PutTraceSegments", "xray:PutTelemetryRecords", "xray:GetSamplingRules", "xray:GetSamplingTargets"]
        Resource = "arn:aws:xray:${data.aws_region.current.id}:${data.aws_caller_identity.current.account_id}:trace/*"
      },
      {
        Effect    = "Allow"
        Action    = ["cloudwatch:PutMetricData"]
        Resource  = "*" # tfsec:ignore:aws-iam-no-policy-wildcards — required for PutMetricData
        Condition = { StringEquals = { "cloudwatch:namespace" = "bedrock-agentcore" } }
      },
    ]
  })
}

resource "aws_iam_policy" "agentcore" {
  name = "${var.role_name}-agentcore"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid    = "WorkloadIdentity"
        Effect = "Allow"
        Action = [
          "bedrock-agentcore:GetWorkloadAccessToken",
          "bedrock-agentcore:GetWorkloadAccessTokenForJWT",
          "bedrock-agentcore:GetWorkloadAccessTokenForUserId",
        ]
        Resource = [
          "arn:aws:bedrock-agentcore:${data.aws_region.current.id}:${data.aws_caller_identity.current.account_id}:workload-identity-directory/default",
          "arn:aws:bedrock-agentcore:${data.aws_region.current.id}:${data.aws_caller_identity.current.account_id}:workload-identity-directory/default/workload-identity/*",
        ]
      },
      {
        Sid    = "Memory"
        Effect = "Allow"
        Action = [
          "bedrock-agentcore:BatchCreateMemoryRecords",
          "bedrock-agentcore:BatchDeleteMemoryRecords",
          "bedrock-agentcore:BatchUpdateMemoryRecords",
          "bedrock-agentcore:CreateEvent",
          "bedrock-agentcore:DeleteEvent",
          "bedrock-agentcore:GetEvent",
          "bedrock-agentcore:GetMemory",
          "bedrock-agentcore:GetMemoryRecord",
          "bedrock-agentcore:ListActors",
          "bedrock-agentcore:ListEvents",
          "bedrock-agentcore:ListMemoryRecords",
          "bedrock-agentcore:ListSessions",
          "bedrock-agentcore:RetrieveMemoryRecords",
        ]
        Resource = [var.memory_arn]
      },
      {
        Sid      = "Gateway"
        Effect   = "Allow"
        Action   = ["bedrock-agentcore:InvokeGateway", "bedrock-agentcore:ListGatewayTargets"]
        Resource = "arn:aws:bedrock-agentcore:${data.aws_region.current.id}:${data.aws_caller_identity.current.account_id}:gateway/*"
      },
      {
        Sid    = "CodeInterpreter"
        Effect = "Allow"
        Action = [
          "bedrock-agentcore:CreateCodeInterpreter",
          "bedrock-agentcore:StartCodeInterpreterSession",
          "bedrock-agentcore:InvokeCodeInterpreter",
          "bedrock-agentcore:StopCodeInterpreterSession",
          "bedrock-agentcore:DeleteCodeInterpreter",
          "bedrock-agentcore:GetCodeInterpreter",
          "bedrock-agentcore:ListCodeInterpreters",
        ]
        Resource = "*" # tfsec:ignore:aws-iam-no-policy-wildcards — Code Interpreter requires *
      },
    ]
  })
}

resource "aws_iam_policy" "bedrock_services" {
  name = "${var.role_name}-bedrock-services"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["bedrock:Retrieve", "bedrock:RetrieveAndGenerate"]
        Resource = "arn:aws:bedrock:${data.aws_region.current.id}:${data.aws_caller_identity.current.account_id}:knowledge-base/${var.knowledge_base_id}"
      },
      {
        Effect   = "Allow"
        Action   = ["bedrock:ApplyGuardrail"]
        Resource = "arn:aws:bedrock:${data.aws_region.current.id}:${data.aws_caller_identity.current.account_id}:guardrail/${var.guardrail_id}"
      },
    ]
  })
}

resource "aws_iam_policy" "config" {
  name = "${var.role_name}-config"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["ssm:GetParameter", "ssm:GetParameters"]
        Resource = "arn:aws:ssm:${data.aws_region.current.id}:${data.aws_caller_identity.current.account_id}:parameter/hr-agent/*"
      },
      {
        Effect   = "Allow"
        Action   = ["secretsmanager:GetSecretValue"]
        Resource = var.secrets_manager_arns
      },
      {
        Effect   = "Allow"
        Action   = ["kms:Decrypt", "kms:DescribeKey"]
        Resource = [var.secrets_kms_key_arn, var.parameters_kms_key_arn]
      },
    ]
  })
}

resource "aws_iam_policy" "storage" {
  name = "${var.role_name}-storage"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject", "s3:PutObject", "s3:ListBucket"]
        Resource = var.s3_bucket_arns
      },
      {
        Effect   = "Allow"
        Action   = ["dynamodb:GetItem", "dynamodb:Scan", "dynamodb:Query"]
        Resource = [var.dynamodb_table_arn]
      },
    ]
  })
}

resource "aws_iam_role_policy_attachment" "attach" {
  for_each = {
    bedrock          = aws_iam_policy.bedrock.arn
    ecr              = aws_iam_policy.ecr.arn
    logging          = aws_iam_policy.logging.arn
    monitoring       = aws_iam_policy.monitoring.arn
    agentcore        = aws_iam_policy.agentcore.arn
    bedrock_services = aws_iam_policy.bedrock_services.arn
    config           = aws_iam_policy.config.arn
    storage          = aws_iam_policy.storage.arn
  }
  role       = aws_iam_role.runtime.name
  policy_arn = each.value
}
