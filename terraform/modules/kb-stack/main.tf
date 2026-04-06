# ── S3 bucket for KB documents ───────────────────────────────────────────────

resource "aws_s3_bucket" "kb" {
  bucket_prefix = "${var.name}-kb-"
}

resource "aws_s3_bucket_versioning" "kb" {
  bucket = aws_s3_bucket.kb.id
  versioning_configuration { status = "Enabled" }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "kb" {
  bucket = aws_s3_bucket.kb.id
  rule {
    apply_server_side_encryption_by_default { sse_algorithm = "AES256" }
  }
}

resource "aws_s3_bucket_public_access_block" "kb" {
  bucket                  = aws_s3_bucket.kb.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket" "kb_access_logs" {
  bucket_prefix = "${var.name}-kb-logs-"
}

resource "aws_s3_bucket_public_access_block" "kb_access_logs" {
  bucket                  = aws_s3_bucket.kb_access_logs.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "kb_access_logs" {
  bucket = aws_s3_bucket.kb_access_logs.id
  rule {
    apply_server_side_encryption_by_default { sse_algorithm = "AES256" }
  }
}

resource "aws_s3_bucket_logging" "kb" {
  bucket        = aws_s3_bucket.kb.id
  target_bucket = aws_s3_bucket.kb_access_logs.id
  target_prefix = "access-logs/"
}

resource "aws_s3_bucket_lifecycle_configuration" "kb" {
  bucket = aws_s3_bucket.kb.id
  rule {
    id     = "kb-lifecycle"
    status = "Enabled"
    filter {}
    abort_incomplete_multipart_upload { days_after_initiation = 7 }
    transition {
      days          = 30
      storage_class = "STANDARD_IA"
    }
    transition {
      days          = 90
      storage_class = "GLACIER"
    }
  }
}

# Upload HR policy document
resource "aws_s3_object" "hr_policy" {
  bucket       = aws_s3_bucket.kb.bucket
  key          = "policies/hr-policy-manual.md"
  source       = var.hr_policy_path
  content_type = "text/markdown"
  etag         = filemd5(var.hr_policy_path)
}

# ── IAM role for Bedrock KB ───────────────────────────────────────────────────
resource "aws_iam_role" "kb" {
  name = "${var.name}-kb-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "bedrock.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy" "kb" {
  name = "${var.name}-kb-policy"
  role = aws_iam_role.kb.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["bedrock:InvokeModel"]
        Resource = var.kb_model_arn
      },
      {
        Effect   = "Allow"
        Action   = ["s3:ListBucket", "s3:GetObject"]
        Resource = [aws_s3_bucket.kb.arn, "${aws_s3_bucket.kb.arn}/*"]
      },
      {
        # S3 Vectors permissions required for S3_VECTORS KB storage type
        Effect   = "Allow"
        Action   = [
          "s3vectors:ListIndexes",
          "s3vectors:ListVectorBuckets",
          "s3vectors:ListVectors",
          "s3vectors:GetVectorBucket",
          "s3vectors:GetVectors",
          "s3vectors:GetIndex",
          "s3vectors:PutVectorBucketPolicy",
          "s3vectors:PutVectors",
          "s3vectors:CreateVectorBucket",
          "s3vectors:CreateIndex",
          "s3vectors:QueryVectors",
          "s3vectors:GetVectorBucketPolicy",
        ]
        Resource = "*" # tfsec:ignore:aws-iam-no-policy-wildcards — S3 Vectors requires *
      },
    ]
  })
}

# ── Knowledge Base ────────────────────────────────────────────────────────────

module "knowledge_base" {
  source = "../knowledge-base"

  kb_name            = "${var.name}-kb"
  kb_role_arn        = aws_iam_role.kb.arn
  s3_bucket_arn      = aws_s3_bucket.kb.arn
  iam_role_policy_id = aws_iam_role_policy.kb.id

  depends_on = [aws_s3_object.hr_policy]
}
