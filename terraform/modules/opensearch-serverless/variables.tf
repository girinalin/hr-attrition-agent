variable "collection_name" {
  type = string
}

variable "index_name" {
  type    = string
  default = "hr-policy-index"
}

variable "vector_field" {
  type    = string
  default = "bedrock-knowledge-base-default-vector"
}

variable "text_field" {
  type    = string
  default = "AMAZON_BEDROCK_TEXT_CHUNK"
}

variable "metadata_field" {
  type    = string
  default = "AMAZON_BEDROCK_METADATA"
}

variable "additional_principals" {
  type    = list(string)
  default = []
}
