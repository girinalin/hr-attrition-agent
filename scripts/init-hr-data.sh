#!/bin/bash
# HR Data Initialization Script
# This script is called by Terraform to initialize HR data asynchronously

set -e

echo "🚀 Starting HR Data Initialization..."

# Check if required environment variables are set
if [ -z "$DATA_BUCKET" ] || [ -z "$RESULTS_BUCKET" ] || [ -z "$EMPLOYEES_TABLE" ]; then
    echo "❌ Error: Required environment variables not set"
    echo "Required: DATA_BUCKET, RESULTS_BUCKET, EMPLOYEES_TABLE"
    exit 1
fi

# Set default values
INIT_TIMEOUT=${INIT_TIMEOUT:-1800}
AWS_REGION=${AWS_REGION:-us-east-1}

echo "📊 Configuration:"
echo "  Data Bucket: $DATA_BUCKET"
echo "  Results Bucket: $RESULTS_BUCKET"
echo "  Employees Table: $EMPLOYEES_TABLE"
echo "  Region: $AWS_REGION"
echo "  Timeout: $INIT_TIMEOUT seconds"
echo ""

# Run the Python initialization script
echo "🐍 Running data initialization..."
python3 "$(dirname "$0")/init-hr-data.py"

echo "✅ HR Data initialization completed successfully!"
