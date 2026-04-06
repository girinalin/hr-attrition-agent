output "knowledge_base_id"  { value = module.knowledge_base.knowledge_base_id }
output "knowledge_base_arn" { value = module.knowledge_base.knowledge_base_arn }
output "data_source_id"     { value = module.knowledge_base.data_source_id }
output "s3_bucket_name"     { value = aws_s3_bucket.kb.bucket }
output "s3_bucket_arn"      { value = aws_s3_bucket.kb.arn }
