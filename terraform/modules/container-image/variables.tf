variable "repository_name" {
  description = "ECR repository name"
  type        = string
}

variable "relative_image_src_path" {
  description = "Path to the agent source folder relative to the Terraform root"
  type        = string
  default     = "../agent"
}

variable "image_tag" {
  description = "Docker image tag"
  type        = string
  default     = "latest"
}

variable "force_image_rebuild" {
  description = "Set true to force rebuild even if source hash is unchanged"
  type        = bool
  default     = false
}

variable "image_build_tool" {
  description = "Either 'docker' or a Docker-compatible alternative e.g. 'finch'"
  type        = string
  default     = "docker"
}
