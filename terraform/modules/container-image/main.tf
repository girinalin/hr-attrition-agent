data "aws_caller_identity" "current" {}
data "aws_region" "current" {}

locals {
  image_src_path = "${path.root}/${var.relative_image_src_path}"
  image_src_hash = sha512(join("", [
    for f in fileset(".", "${local.image_src_path}/**") : filesha512(f)
  ]))

  build_push_cmd = <<-EOT
    aws ecr get-login-password --region ${data.aws_region.current.id} | \
      ${var.image_build_tool} login --username AWS \
      --password-stdin ${aws_ecr_repository.agent.repository_url} && \
    ${var.image_build_tool} build --platform linux/arm64 \
      -t ${aws_ecr_repository.agent.repository_url}:${var.image_tag} \
      ${local.image_src_path} && \
    ${var.image_build_tool} push ${aws_ecr_repository.agent.repository_url}:${var.image_tag}
  EOT
}

resource "aws_ecr_repository" "agent" {
  name                 = var.repository_name
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }

  encryption_configuration {
    encryption_type = "KMS"
  }
}

resource "terraform_data" "image" {
  triggers_replace = [
    aws_ecr_repository.agent.id,
    var.force_image_rebuild ? timestamp() : local.image_src_hash,
  ]

  input = "${aws_ecr_repository.agent.repository_url}:${var.image_tag}"

  provisioner "local-exec" {
    command = local.build_push_cmd
  }
}
