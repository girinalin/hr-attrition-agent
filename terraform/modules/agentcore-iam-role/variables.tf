variable "role_name"            { type = string }
variable "memory_arn"           { type = string }
variable "ecr_repository_arn"   { type = string }
variable "knowledge_base_id"    { type = string }
variable "guardrail_id"         { type = string }
variable "dynamodb_table_arn"   { type = string }
variable "s3_bucket_arns"       { type = list(string) }
variable "secrets_manager_arns" {
  type    = list(string)
  default = []
}
variable "secrets_kms_key_arn"  { type = string }
variable "parameters_kms_key_arn" { type = string }
