output "ecr_repository_arn" { value = aws_ecr_repository.agent.arn }
output "ecr_repository_url" { value = aws_ecr_repository.agent.repository_url }
output "ecr_image_uri"      { value = terraform_data.image.output }
