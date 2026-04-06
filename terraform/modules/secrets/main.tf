data "archive_file" "rotation_lambda" {
  type        = "zip"
  output_path = "${path.module}/rotation_lambda.zip"
  source_file = "${path.module}/rotation_lambda.py"
}

resource "aws_kms_key" "secrets" {
  description             = "KMS key for HR Agent Secrets Manager encryption"
  deletion_window_in_days = 7
}

resource "aws_kms_alias" "secrets" {
  name          = "alias/hr-agent-secrets"
  target_key_id = aws_kms_key.secrets.key_id
}

resource "aws_iam_role" "rotation_lambda" {
  name = "hr-agent-secrets-rotation-lambda"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "lambda.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy_attachment" "rotation_basic" {
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
  role       = aws_iam_role.rotation_lambda.name
}

resource "aws_iam_role_policy" "rotation_secrets" {
  name = "hr-agent-rotation-secrets-policy"
  role = aws_iam_role.rotation_lambda.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = [
        "secretsmanager:DescribeSecret",
        "secretsmanager:GetSecretValue",
        "secretsmanager:PutSecretValue",
        "secretsmanager:UpdateSecretVersionStage",
      ]
      Resource = [aws_secretsmanager_secret.cognito_client_secret.arn]
    }]
  })
}

resource "aws_lambda_function" "rotation" {
  filename         = data.archive_file.rotation_lambda.output_path
  function_name    = "hr-agent-secrets-rotation"
  role             = aws_iam_role.rotation_lambda.arn
  handler          = "rotation_lambda.lambda_handler"
  runtime          = "python3.12"
  timeout          = 30

  tracing_config {
    mode = "Active"
  }
}

resource "aws_lambda_permission" "secrets_manager" {
  statement_id  = "AllowSecretsManager"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.rotation.function_name
  principal     = "secretsmanager.amazonaws.com"
}

resource "aws_secretsmanager_secret" "cognito_client_secret" {
  name       = "hr_agent_cognito_client_secret"
  kms_key_id = aws_kms_key.secrets.key_id
}

resource "aws_secretsmanager_secret_version" "cognito_client_secret" {
  secret_id     = aws_secretsmanager_secret.cognito_client_secret.id
  secret_string = var.cognito_client_secret
}

resource "aws_secretsmanager_secret_rotation" "cognito_client_secret" {
  secret_id           = aws_secretsmanager_secret.cognito_client_secret.id
  rotation_lambda_arn = aws_lambda_function.rotation.arn

  rotation_rules {
    automatically_after_days = 30
  }
}
