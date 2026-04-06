resource "aws_kms_key" "parameters" {
  description             = "KMS key for HR Agent SSM parameter encryption"
  deletion_window_in_days = 7
}

resource "aws_kms_alias" "parameters" {
  name          = "alias/hr-agent-parameters"
  target_key_id = aws_kms_key.parameters.key_id
}

resource "aws_ssm_parameter" "memory_id" {
  name   = "/hr-agent/memory_id"
  type   = "SecureString"
  value  = var.memory_id
  key_id = aws_kms_key.parameters.key_id
}

resource "aws_ssm_parameter" "gateway_url" {
  name   = "/hr-agent/gateway_url"
  type   = "SecureString"
  value  = var.gateway_url
  key_id = aws_kms_key.parameters.key_id
}

resource "aws_ssm_parameter" "knowledge_base_id" {
  name   = "/hr-agent/knowledge_base_id"
  type   = "SecureString"
  value  = var.knowledge_base_id
  key_id = aws_kms_key.parameters.key_id
}

resource "aws_ssm_parameter" "cognito_client_id" {
  name   = "/hr-agent/cognito_client_id"
  type   = "SecureString"
  value  = var.cognito_client_id
  key_id = aws_kms_key.parameters.key_id
}

resource "aws_ssm_parameter" "cognito_token_url" {
  name   = "/hr-agent/cognito_token_url"
  type   = "SecureString"
  value  = var.cognito_token_url
  key_id = aws_kms_key.parameters.key_id
}

resource "aws_ssm_parameter" "guardrail_id" {
  name   = "/hr-agent/guardrail_id"
  type   = "SecureString"
  value  = var.guardrail_id
  key_id = aws_kms_key.parameters.key_id
}

resource "aws_ssm_parameter" "data_bucket" {
  name   = "/hr-agent/data_bucket"
  type   = "SecureString"
  value  = var.data_bucket
  key_id = aws_kms_key.parameters.key_id
}

resource "aws_ssm_parameter" "results_bucket" {
  name   = "/hr-agent/results_bucket"
  type   = "SecureString"
  value  = var.results_bucket
  key_id = aws_kms_key.parameters.key_id
}
