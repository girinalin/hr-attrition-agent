#!/bin/bash
set -euo pipefail

AWS_PROFILE="${AWS_PROFILE:-hds-dev}"
AWS_REGION="${AWS_REGION:-us-east-1}"
export AWS_PROFILE AWS_REGION

echo "🚀 HR Attrition Agent — Deployment"
echo "===================================="

ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo "  Account : $ACCOUNT_ID"
echo "  Region  : $AWS_REGION"
echo "  Profile : $AWS_PROFILE"
echo ""

cd "$(dirname "$0")/terraform"

# ── 1. Validate backend config exists ────────────────────────────────────────
if [ ! -f backend.hcl ]; then
  echo "❌ terraform/backend.hcl not found."
  echo "   Copy backend.hcl.example → backend.hcl and fill in your S3 bucket details."
  exit 1
fi

# ── 2. Terraform init with S3 backend ────────────────────────────────────────
echo "🔧 terraform init..."
terraform init -upgrade -backend-config=backend.hcl

echo "✅ terraform validate..."
terraform validate

# ── 3. Plan ───────────────────────────────────────────────────────────────────
echo "📋 terraform plan..."
terraform plan \
  -var="aws_region=$AWS_REGION" \
  -var="enable_data_init=true" \
  -out=tfplan

echo ""
read -p "Proceed with terraform apply? (y/N): " -n 1 -r; echo
[[ $REPLY =~ ^[Yy]$ ]] || { echo "Cancelled."; exit 1; }

# ── 4. Apply — builds+pushes image automatically via container-image module ──
echo "🏗️  terraform apply..."
echo "    (Docker build+push runs automatically via terraform_data)"
terraform apply tfplan

# ── 5. Trigger KB ingestion ───────────────────────────────────────────────────
echo ""
echo "📚 Starting Knowledge Base ingestion..."
KB_ID=$(terraform output -raw knowledge_base_id)
DS_ID=$(terraform output -raw data_source_id)

aws bedrock-agent start-ingestion-job \
  --knowledge-base-id "$KB_ID" \
  --data-source-id "$DS_ID" \
  --region "$AWS_REGION"

echo "✅ KB ingestion started (runs async — takes ~2 min)"

# ── 6. Summary ────────────────────────────────────────────────────────────────
echo ""
echo "🎉 Deployment complete!"
echo ""
terraform output
echo ""
echo "📝 Next steps:"
echo "  1. Wait ~2 min for KB ingestion to finish"
echo "  2. Test: $(terraform output -raw test_command)"
echo "  3. Start backend: cd ../backend && uvicorn main:app --reload"
echo "  4. Start frontend: cd ../frontend && npm run dev"
