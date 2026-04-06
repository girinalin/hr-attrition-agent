output "agent_runtime_arn"    { value = aws_bedrockagentcore_agent_runtime.hr.agent_runtime_arn }
output "agent_runtime_id"     { value = aws_bedrockagentcore_agent_runtime.hr.agent_runtime_id }
output "gateway_url"          { value = aws_bedrockagentcore_gateway.hr.gateway_url }
output "gateway_id"           { value = aws_bedrockagentcore_gateway.hr.gateway_id }
output "memory_id"            { value = aws_bedrockagentcore_memory.hr.id }
output "knowledge_base_id"    { value = var.knowledge_base_id }
output "ecr_repository_url"   { value = module.container_image.ecr_repository_url }
output "ecr_image_uri"        { value = module.container_image.ecr_image_uri }
output "data_bucket"          { value = aws_s3_bucket.data.bucket }
output "results_bucket"       { value = aws_s3_bucket.results.bucket }
output "employees_table"      { value = aws_dynamodb_table.employees.name }
output "cognito_user_pool_id" { value = module.cognito.user_pool_id }
output "cognito_client_id"    { value = module.cognito.user_pool_client_id }
output "cognito_token_url"    { value = module.cognito.oauth_token_url }
output "guardrail_id"         { value = module.guardrail.guardrail_id }

output "test_command" {
  value = "python3 scripts/test_hr_agent.py ${aws_bedrockagentcore_agent_runtime.hr.agent_runtime_arn}"
}
