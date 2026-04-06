#!/bin/bash
# Destroy HR Attrition Agent Infrastructure

set -e

echo "🗑️ Destroying HR Attrition Agent Infrastructure"
echo "==============================================="

# Check if AWS CLI is configured
if ! aws sts get-caller-identity &> /dev/null; then
    echo "❌ AWS CLI not configured."
    exit 1
fi

# Navigate to terraform directory
cd terraform

# Check if terraform is initialized
if [ ! -d ".terraform" ]; then
    echo "❌ Terraform not initialized. Run ./deploy.sh first."
    exit 1
fi

# Ask for confirmation
echo "⚠️ This will destroy all resources including:"
echo "  - AgentCore runtime and tools"
echo "  - RDS PostgreSQL database"
echo "  - S3 buckets and data"
echo "  - ECR repository and images"
echo "  - IAM roles and policies"
echo ""
read -p "🗑️ Are you sure you want to destroy everything? (y/N): " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "❌ Destruction cancelled."
    exit 1
fi

# Destroy infrastructure
echo "🏗️ Destroying infrastructure..."
terraform destroy -auto-approve

echo ""
echo "🎉 Infrastructure destroyed successfully!"
echo ""
echo "📝 Note: Some resources may take time to fully delete."
echo "Check AWS console for any remaining resources."</content>
<parameter name="filePath">/Users/ncgiri/bedrock-agentic-ai/hr-attrition-agent/destroy.sh