variable "aws_region" {
  description = "AWS region"
  type        = string
  validation {
    condition     = can(regex("^[a-z]{2}-[a-z]+-\\d{1}$", var.aws_region))
    error_message = "Must be a valid AWS region (e.g. us-east-1)"
  }
}

variable "stack_name" {
  description = "Stack name prefix for all resources"
  type        = string
  default     = "hr-attrition"
}

variable "environment" {
  description = "Environment name"
  type        = string
  default     = "dev"
}

variable "force_image_rebuild" {
  description = "Set true to force rebuild and push of container image even if source seems unchanged"
  type        = bool
  default     = false
}

variable "container_image_build_tool" {
  description = "Either 'docker' or a Docker-compatible alternative e.g. 'finch'"
  type        = string
  default     = "docker"
}

variable "enable_data_init" {
  description = "Run one-time HR data initialization (set false after first run)"
  type        = bool
  default     = false
}

variable "knowledge_base_id" {
  description = "Existing Bedrock Knowledge Base ID to reuse"
  type        = string
  default     = "GSPTJQA0XU"
}
