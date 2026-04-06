variable "name" {
  description = "Name prefix for KB stack resources"
  type        = string
}

variable "hr_policy_path" {
  description = "Local path to the HR policy markdown file"
  type        = string
}

variable "kb_model_arn" {
  description = "ARN of the embedding model"
  type        = string
  default     = "arn:aws:bedrock:us-east-1::foundation-model/amazon.titan-embed-text-v2:0"
}
