data "aws_region" "current" {}

resource "random_string" "domain_suffix" {
  length  = 8
  special = false
  upper   = false
}

resource "aws_cognito_user_pool" "hr" {
  name = var.user_pool_name

  password_policy {
    minimum_length    = 8
    require_lowercase = true
    require_numbers   = true
    require_symbols   = true
    require_uppercase = true
  }

  auto_verified_attributes = ["email"]
  username_attributes      = ["email"]

  schema {
    attribute_data_type = "String"
    name                = "email"
    required            = true
    mutable             = true
  }
}

resource "aws_cognito_user_pool_domain" "hr" {
  domain       = "${var.user_pool_name}-${random_string.domain_suffix.result}"
  user_pool_id = aws_cognito_user_pool.hr.id
}

resource "aws_cognito_resource_server" "hr" {
  identifier   = "hr-agent-api"
  name         = "HR Agent API"
  user_pool_id = aws_cognito_user_pool.hr.id

  scope {
    scope_name        = "runtime:invoke"
    scope_description = "Invoke AgentCore Runtime"
  }

  scope {
    scope_name        = "gateway:invoke"
    scope_description = "Invoke AgentCore Gateway MCP tools"
  }
}

resource "aws_cognito_user_pool_client" "app" {
  name         = "${var.user_pool_name}-client"
  user_pool_id = aws_cognito_user_pool.hr.id

  generate_secret = true

  allowed_oauth_flows_user_pool_client = true
  allowed_oauth_flows                  = ["client_credentials"]
  allowed_oauth_scopes = [
    "hr-agent-api/runtime:invoke",
    "hr-agent-api/gateway:invoke",
  ]

  access_token_validity = 1
  token_validity_units {
    access_token = "hours"
  }

  depends_on = [aws_cognito_resource_server.hr]
}
