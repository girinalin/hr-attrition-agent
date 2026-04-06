#!/bin/bash
set -euo pipefail

AWS_PROFILE="${AWS_PROFILE:-hds-dev}"
AWS_REGION="${AWS_REGION:-us-east-1}"
export AWS_PROFILE AWS_REGION

echo "🗑️  HR Attrition Agent — Destroy"
echo "================================="
echo "  Profile : $AWS_PROFILE"
echo "  Region  : $AWS_REGION"
echo ""

cd "$(dirname "$0")/terraform"

if [ ! -d ".terraform" ]; then
  echo "❌ Terraform not initialized. Run ./deploy.sh first."
  exit 1
fi

echo "⚠️  This will permanently destroy:"
echo "  - AgentCore Runtime, Gateway, Memory"
echo "  - ECR repository and images"
echo "  - Lambda functions"
echo "  - DynamoDB employees table"
echo "  - S3 buckets and all data"
echo "  - Cognito user pool"
echo "  - KMS keys, SSM parameters, Secrets"
echo "  - IAM roles and policies"
echo "  - Bedrock Guardrails"
echo ""
read -p "Are you sure? Type 'destroy' to confirm: " CONFIRM
[ "$CONFIRM" = "destroy" ] || { echo "Cancelled."; exit 1; }

# ── Empty S3 buckets (required before destroy) ────────────────────────────────
echo ""
echo "🪣 Emptying S3 buckets..."
for OUTPUT in data_bucket results_bucket; do
  BUCKET=$(terraform output -raw $OUTPUT 2>/dev/null || true)
  if [ -n "$BUCKET" ]; then
    echo "  Emptying s3://$BUCKET"
    aws s3 rm s3://$BUCKET --recursive --region $AWS_REGION 2>/dev/null || true
  fi
done

# ── Terraform destroy ─────────────────────────────────────────────────────────
echo ""
echo "🏗️  Running terraform destroy..."
terraform destroy \
  -var="aws_region=$AWS_REGION" \
  -auto-approve

echo ""
echo "✅ Infrastructure destroyed."
echo ""
echo "📝 The Terraform state bucket is NOT managed by Terraform."
echo "   Delete it manually if no longer needed:"
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo "   aws s3 rb s3://hr-attrition-tfstate-${ACCOUNT_ID} --force"
