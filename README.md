# HR Attrition Strategist Agent

An intelligent agentic AI solution for HR analytics built on **AWS Bedrock AgentCore**. HR managers can converse with the agent to identify at-risk employees, compare department attrition hotspots, plan retention actions, and look up HR policies — all backed by live data.

## Architecture

```
React Frontend (Vite/TSX)
        │
FastAPI Backend  ──── Cognito M2M token ────▶ AgentCore Runtime
        │                                            │
        │                                    LangGraph ReAct Agent
        │                                    (Amazon Nova Pro)
        │                                            │
        │                          ┌─────────────────┼──────────────────┐
        │                          │                 │                  │
        │                   Local Tools       Gateway Tools       Memory Tools
        │                   ─────────────     ─────────────       ────────────
        │                   ML risk model     get_employee        recall_sessions
        │                   sentiment (S3)    _profile            save_intervention
        │                   store_report      dept_summary
        │                   code_interpreter  list_high_risk
        │                                     search_policies
        │
        │              AgentCore Gateway (MCP) ──▶ 4 Lambda functions
        │                                               │
        │                                    DynamoDB (1,470 employees)
        │                                    Bedrock KB (HR Policy Manual)
        │
        └── AgentCore Memory ── AgentCore Guardrails (PII + content)
```

## Prerequisites

| Tool | Version |
|---|---|
| Terraform | >= 1.6 |
| AWS CLI | >= 2.x, configured with appropriate permissions |
| Docker | Any recent version |
| Python | 3.11+ |
| Node.js | 18+ |

**Required AWS permissions:** Bedrock AgentCore, ECR, Lambda, DynamoDB, S3, Cognito, SSM, Secrets Manager, IAM, KMS, CloudWatch Logs.

**Bedrock model access:** Enable `amazon.nova-pro-v1:0` and `amazon.titan-embed-text-v2:0` in your AWS account via the Bedrock console.

---

## Deployment

### 1. Clone and configure

```bash
git clone <repo-url>
cd hr-attrition-agent
```

### 2. Create Terraform remote state bucket

```bash
export AWS_PROFILE=<your-profile>
export AWS_REGION=us-east-1
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

# S3 state bucket
aws s3api create-bucket --bucket hr-attrition-tfstate-${ACCOUNT_ID} --region us-east-1
aws s3api put-bucket-versioning --bucket hr-attrition-tfstate-${ACCOUNT_ID} \
  --versioning-configuration Status=Enabled
aws s3api put-bucket-encryption --bucket hr-attrition-tfstate-${ACCOUNT_ID} \
  --server-side-encryption-configuration \
  '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}'
aws s3api put-public-access-block --bucket hr-attrition-tfstate-${ACCOUNT_ID} \
  --public-access-block-configuration \
  "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true"
```

### 3. Configure Terraform backend

```bash
cp terraform/backend.hcl.example terraform/backend.hcl
```

Edit `terraform/backend.hcl`:
```hcl
bucket       = "hr-attrition-tfstate-<your-account-id>"
region       = "us-east-1"
use_lockfile = true
encrypt      = true
```

### 4. Deploy infrastructure

```bash
chmod +x deploy.sh
./deploy.sh
```

The script will:
1. Run `terraform init`, `validate`, `plan`
2. Prompt for confirmation before applying
3. Build and push the Docker image to ECR automatically (via `terraform_data`)
4. Trigger Bedrock Knowledge Base ingestion of the HR Policy Manual
5. Print all outputs including the agent runtime ARN

> **Note:** First deployment takes ~10–15 minutes. The container image build runs inside Terraform via `terraform_data`.

### 5. Seed HR data

```bash
export AWS_PROFILE=<your-profile>
export AWS_REGION=us-east-1

# Read bucket names from Terraform outputs
cd terraform
export EMPLOYEES_TABLE=$(terraform output -raw employees_table)
export DATA_BUCKET=$(terraform output -raw data_bucket)
export RESULTS_BUCKET=$(terraform output -raw results_bucket)
cd ..

# Seed 1,470 employees into DynamoDB + synthetic communication logs into S3
pip install boto3 faker numpy
python3 scripts/init-hr-data.py
```

### 6. Upload HR policy to Knowledge Base

```bash
export AWS_PROFILE=<your-profile>

# Get KB details from Terraform outputs
cd terraform
KB_ID=$(terraform output -raw knowledge_base_id)
cd ..

# Upload policy document to the KB S3 bucket
# (replace with your KB's S3 bucket — visible in Bedrock console)
aws s3 cp data/policies/hr-policy-manual.md \
  s3://<your-kb-bucket>/policies/hr-policy-manual.md

# Trigger ingestion
aws bedrock-agent start-ingestion-job \
  --knowledge-base-id ${KB_ID} \
  --data-source-id <your-data-source-id> \
  --region us-east-1
```

> **Tip:** Run `aws bedrock-agent list-data-sources --knowledge-base-id ${KB_ID}` to get the data source ID.

### 7. Test the agent

```bash
export AWS_PROFILE=<your-profile>
export AWS_REGION=us-east-1

cd terraform
AGENT_ARN=$(terraform output -raw agent_runtime_arn)
cd ..

python3 scripts/test_hr_agent.py ${AGENT_ARN}
```

Expected: **5/5 scenarios pass** — employee risk review, department hotspot, retention planning, memory continuity, policy lookup.

### 8. Start the UI

**Terminal 1 — Backend:**
```bash
cd backend
export AWS_PROFILE=<your-profile>
export AWS_REGION=us-east-1
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

**Terminal 2 — Frontend:**
```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**

---

## Project Structure

```
hr-attrition-agent/
├── agent/                          # AgentCore Runtime container
│   ├── hr_agent_backend/
│   │   ├── agent.py               # LangGraph ReAct agent factory
│   │   ├── gateway.py             # AgentCore Gateway MCP tools
│   │   ├── memory.py              # AgentCore Memory tools
│   │   ├── server.py              # FastAPI /invocations endpoint
│   │   ├── settings.py            # Config from SSM Parameter Store
│   │   └── tools.py               # Local tools (ML risk, sentiment, S3)
│   ├── Dockerfile
│   └── pyproject.toml
├── backend/                        # Local FastAPI proxy
│   ├── main.py                    # Proxies React → AgentCore Runtime
│   └── requirements.txt
├── frontend/                       # React/Vite/TypeScript UI
│   └── src/
│       ├── App.tsx
│       └── components/
├── gateway-lambda/                 # Lambda functions for AgentCore Gateway
│   └── hr_tools_handler.py        # 4 handlers: profile, dept, high-risk, policies
├── terraform/                      # Infrastructure as Code
│   ├── terraform.tf               # S3 backend + AWS provider
│   ├── main.tf                    # All resources
│   ├── variables.tf
│   ├── outputs.tf
│   ├── backend.hcl.example        # Copy to backend.hcl and fill in
│   └── modules/
│       ├── agentcore-iam-role/    # Runtime IAM role + policies
│       ├── cognito/               # User pool + M2M client
│       ├── container-image/       # ECR + automated Docker build/push
│       ├── guardrails/            # Bedrock Guardrails (PII + content)
│       ├── kb-stack/              # S3 + Knowledge Base
│       ├── knowledge-base/        # Bedrock KB (S3_VECTORS)
│       ├── parameters/            # KMS-encrypted SSM parameters
│       └── secrets/               # KMS-encrypted Secrets Manager
├── scripts/
│   ├── init-hr-data.py            # Seeds DynamoDB + S3 with 1,470 employees
│   └── test_hr_agent.py           # 5-scenario end-to-end test suite
├── data/policies/
│   └── hr-policy-manual.md        # HR Policy Manual (indexed into KB)
├── deploy.sh                       # Full deployment script
└── destroy.sh                      # Teardown script
```

---

## Configuration

All runtime configuration is stored in **KMS-encrypted SSM Parameter Store** — the agent container reads these at startup, no env vars needed beyond `AWS_REGION`.

| SSM Parameter | Description |
|---|---|
| `/hr-agent/agent_runtime_arn` | AgentCore Runtime ARN |
| `/hr-agent/memory_id` | AgentCore Memory ID |
| `/hr-agent/gateway_url` | AgentCore Gateway MCP URL |
| `/hr-agent/knowledge_base_id` | Bedrock Knowledge Base ID |
| `/hr-agent/cognito_client_id` | Cognito app client ID |
| `/hr-agent/cognito_token_url` | Cognito OAuth2 token endpoint |
| `/hr-agent/guardrail_id` | Bedrock Guardrail ID |
| `/hr-agent/data_bucket` | S3 bucket for communication logs |
| `/hr-agent/results_bucket` | S3 bucket for analysis reports |

The Cognito client secret is stored in **Secrets Manager** under `hr_agent_cognito_client_secret`.

---

## Agent Scenarios

| Scenario | Tools Used | Data Source |
|---|---|---|
| Employee Risk Review | `get_employee_profile` → `analyze_attrition_risk` → `get_employee_sentiment` → `store_analysis_report` | DynamoDB, S3, ML model |
| Department Hotspot | `get_department_summary` × 3 (parallel) | DynamoDB |
| Retention Planning | `recall_previous_sessions` → `get_employee_profile` → `search_hr_policies` → `save_intervention` | Memory, DynamoDB, KB |
| Memory Continuity | `recall_previous_sessions` | AgentCore Memory |
| Policy Lookup | `search_hr_policies` | Bedrock Knowledge Base |

---

## Redeploying After Code Changes

When you change agent code (`agent/`):

```bash
# Terraform detects source hash change and rebuilds automatically
cd terraform
terraform apply -var="aws_region=us-east-1" -var="enable_data_init=false"

# Force rebuild even if hash unchanged
terraform apply -var="aws_region=us-east-1" -var="enable_data_init=false" \
  -var="force_image_rebuild=true"
```

When you change Lambda code (`gateway-lambda/`):

```bash
cd terraform
terraform apply -var="aws_region=us-east-1" -var="enable_data_init=false"
# Terraform detects source_code_hash change and updates Lambda automatically
```

---

## Destroy

```bash
chmod +x destroy.sh
./destroy.sh
```

The script will:
1. Confirm you want to destroy
2. Run `terraform destroy -auto-approve`

> **Note:** S3 buckets with data will fail to destroy if not empty. Empty them first:
> ```bash
> export AWS_PROFILE=<your-profile>
> cd terraform
> aws s3 rm s3://$(terraform output -raw data_bucket) --recursive
> aws s3 rm s3://$(terraform output -raw results_bucket) --recursive
> ```

The Terraform state S3 bucket is **not** managed by Terraform and must be deleted manually if desired:
```bash
aws s3 rb s3://hr-attrition-tfstate-<account-id> --force
```

---

## Security

- All SSM parameters and secrets are KMS-encrypted with dedicated keys
- AgentCore Runtime and Gateway both enforce Cognito JWT authentication
- IAM roles follow least-privilege with `aws:SourceAccount` trust conditions
- Bedrock Guardrails anonymize employee PII (SSN, phone, email) in responses
- S3 buckets have versioning, SSE-AES256, and public access blocked
- ECR repository has image scanning on push

---

## Troubleshooting

**`terraform init` fails with backend error**
- Ensure `terraform/backend.hcl` exists and the S3 bucket is created (Step 2–3)

**Docker build fails during `terraform apply`**
- Ensure Docker is running: `docker info`
- For Apple Silicon: the image builds for `linux/arm64` (AgentCore runs on ARM)

**Agent returns "Gateway tool error"**
- Check Lambda logs: `aws logs tail /aws/lambda/hr-attrition-get-dept-summary --since 10m`
- Verify DynamoDB has data: `aws dynamodb scan --table-name hr-attrition-employees --select COUNT`

**`424 Failed Dependency` from AgentCore**
- Usually a model error on complex tool chains — the agent uses Nova Pro which handles these well
- Check runtime logs: `aws logs tail /aws/bedrock-agentcore/runtimes/<runtime-id>-DEFAULT --since 5m`

**KB search returns no results**
- Ensure ingestion job completed: `aws bedrock-agent get-ingestion-job --knowledge-base-id <id> --data-source-id <id> --ingestion-job-id <id>`
- Re-trigger ingestion if needed (Step 6)
