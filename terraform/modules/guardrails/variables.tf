variable "guardrail_name" {
  type = string
}

variable "description" {
  type    = string
  default = "HR Attrition Agent guardrail — PII protection and content filtering"
}

variable "blocked_input_messaging" {
  type    = string
  default = "Your input contains content that violates HR policy guidelines."
}

variable "blocked_outputs_messaging" {
  type    = string
  default = "The response was blocked to protect employee data and policy compliance."
}
