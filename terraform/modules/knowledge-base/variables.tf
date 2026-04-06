variable "kb_name"           { type = string }
variable "kb_role_arn"       { type = string }
variable "s3_bucket_arn"     { type = string }
variable "iam_role_policy_id" {
  type        = string
  description = "ID of the KB IAM role policy — triggers IAM consistency delay"
}
