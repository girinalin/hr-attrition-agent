# HR Attrition Prediction Agent

An intelligent agentic AI solution for HR analytics that predicts employee attrition risk and provides personalized retention strategies using AWS AgentCore.

## 🎯 Solution Overview

This project demonstrates how agentic AI can transform HR operations by proactively identifying at-risk employees through:

- **Predictive Analytics**: Machine learning models for attrition risk scoring
- **Multi-Modal Data**: Quantitative (performance, compensation) + Qualitative (sentiment, feedback)
- **Periodic Data Refresh**: HR analytics data updated via one-time initialization and manual refreshes
- **Personalized Interventions**: AI-generated retention strategies

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                HR Attrition Prediction Agent                 │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
│  │   Browser   │  │Code         │  │   Memory    │         │
│  │   Tool      │  │Interpreter  │  │   Tool      │         │
│  │             │  │ Tool        │  │             │         │
│  └─────────────┘  └─────────────┘  └─────────────┘         │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
│  │Market Intel │  │Statistical  │  │Employee    │         │
│  │             │  │Analysis     │  │Profiles     │         │
│  └─────────────┘  └─────────────┘  └─────────────┘         │
└─────────────────────────────────────────────────────────────┘
```

## 🚀 Async Analysis Feature

The agent now supports long-running, asynchronous analysis that demonstrates complex code interpreter execution:

### Key Features
- **Async Processing**: Analysis runs in background with job tracking
- **Status Polling**: Real-time progress updates via REST API
- **Complex ML Modeling**: Hyperparameter tuning, cross-validation, bootstrap confidence intervals
- **Micro VM Strategy**: Code interpreter executes intensive computations in isolated environment

### API Endpoints
- `POST /api/analyze` - Start async analysis (returns job ID)
- `GET /api/analyze/{job_id}` - Check analysis status and results

### Frontend Integration
- **Start Analysis Button**: Triggers comprehensive ML modeling
- **Progress Updates**: Polls status every 5 seconds during analysis
- **Result Display**: Shows detailed risk scores, confidence intervals, and recommendations

### Technical Demonstration
The analysis showcases:
- **GridSearchCV** for hyperparameter optimization
- **Cross-validation** for model robustness
- **Bootstrap sampling** for confidence intervals
- **Feature importance** analysis
- **Real-time progress** updates via async status tracking

## �📊 Data Strategy

### Primary Dataset
- **IBM HR Analytics Attrition Dataset** (1,470 employees)
- Extended with calculated features (tenure, engagement scores, risk segments)

### Synthetic Augmentation
- **Exit Interview Transcripts**: Realistic qualitative insights
- **Communication Logs**: Slack/Teams sentiment analysis
- **Performance Reviews**: Career development context
- **Survey Responses**: Engagement and satisfaction metrics

### Storage Architecture
- **Tabular Data**: RDS PostgreSQL for structured analytics
- **Unstructured Text**: Bedrock Knowledge Bases for semantic search
- **Periodic Data Refresh**: HR analytics data updated via one-time initialization and manual refreshes

## 🚀 One-Time Data Initialization

This project includes a one-time data initialization path for HR data ingestion, configured via `config/data-sources.json` and optional local collection scripts.

### Supported Data Sources
- **HRIS Systems**: Workday, ADP, SAP SuccessFactors, BambooHR
- **Databases**: Direct database connections (PostgreSQL, MySQL, SQL Server)
- **Communication Platforms**: Slack, Microsoft Teams
- **Survey Platforms**: Qualtrics, SurveyMonkey, Google Forms
- **File Uploads**: CSV, Excel, JSON files from S3 or local storage

### Deployment Options

#### One-Time Initialization
```bash
# Deploy Terraform infrastructure
cd terraform
terraform init
terraform apply

# Run one-time HR data initialization
../scripts/init-hr-data.sh
```

#### Local Collection (Development)
```bash
# Collect from all sources locally
python scripts/collect-hr-data.py --all

# Collect from a specific source locally
python scripts/collect-hr-data.py --source workday
```

### Configuration

Create `config/data-sources.json`:

```json
[
  {
    "source_type": "hris",
    "source_name": "workday",
    "credentials_secret": "hr-data-collection/workday-api",
    "endpoint_url": "https://your-workday-instance.com/api/v1"
  },
  {
    "source_type": "database",
    "source_name": "hr_database",
    "credentials_secret": "hr-data-collection/hr-db"
  },
  {
    "source_type": "communication",
    "source_name": "slack",
    "credentials_secret": "hr-data-collection/slack-api"
  }
]
```

### Security Setup

Store API credentials in AWS Secrets Manager:

```bash
# Workday API credentials
aws secretsmanager create-secret \
  --name hr-data-collection/workday-api \
  --secret-string '{"api_token":"your-token","endpoint":"https://api.workday.com"}'

# Database credentials
aws secretsmanager create-secret \
  --name hr-data-collection/hr-db \
  --secret-string '{"username":"hr_user","password":"secure-password","host":"hr-db.company.com","database":"hr_prod"}'

# Slack API credentials
aws secretsmanager create-secret \
  --name hr-data-collection/slack-api \
  --secret-string '{"bot_token":"xoxb-your-bot-token"}'
```

### Data Flow

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│  HR Systems │───▶│  Collector  │───▶│     S3      │
│             │    │             │    │  Raw Data   │
│  Databases  │    │  Service    │    │             │
│             │    │             │    └─────────────┘
│  APIs       │    └─────────────┘           │
│             │                              ▼
│  Files      │                     ┌─────────────┐
└─────────────┘                     │ Processing │
                                    │  Pipeline  │
                                    └─────────────┘
                                           │
                                           ▼
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│ PostgreSQL  │    │ Knowledge   │    │  Results   │
│  Database   │    │   Bases     │    │    S3      │
└─────────────┘    └─────────────┘    └─────────────┘
```

## �🚀 Quick Start

### Prerequisites
- Terraform >= 1.6
- AWS CLI configured
- Python 3.11+
- Access to Bedrock models

### Deployment

```bash
# Initialize and deploy infrastructure
cd terraform
terraform init
terraform plan
terraform apply

# Initialize HR data (runs asynchronously after deployment)
./scripts/init-hr-data.sh
```

### Testing

```bash
# Test the agent
python scripts/test_hr_agent.py $(terraform output -raw agent_runtime_arn)
```

## 📁 Project Structure

```
hr-attrition-agent/
├── terraform/                 # Infrastructure as Code
│   ├── main.tf               # AgentCore runtime and tools
│   ├── variables.tf          # Configuration variables
│   ├── outputs.tf            # Deployment outputs
│   ├── iam.tf               # IAM roles and policies
│   ├── rds.tf               # PostgreSQL database
│   ├── bedrock-kb.tf        # Knowledge bases for text
│   └── data-init.tf         # Async data initialization
├── agent-code/               # Agent implementation
│   ├── hr_agent.py          # Main agent logic
│   ├── Dockerfile           # Container configuration
│   └── requirements.txt     # Python dependencies
├── scripts/                  # Utility scripts
│   ├── init-hr-data.py      # Data generation pipeline
│   ├── collect-hr-data.py   # Optional manual HR data collection helper
│   ├── test_hr_agent.py     # Agent testing
│   └── deploy.sh            # Deployment helper
├── config/                  # Configuration files
│   └── data-sources.json    # Data collection sources
├── data/                     # Data assets
│   ├── ibm-attrition.csv    # Base dataset
│   ├── synthetic/           # Generated qualitative data
│   └── schemas/             # Data validation schemas
├── .github/workflows/       # CI/CD pipelines
│   ├── terraform.yml        # Infrastructure validation
│   ├── build.yml            # Docker build and test
│   └── deploy.yml           # Deployment pipeline
└── README.md                # This file
```

## 🔄 Data Initialization Strategy

**Why Async Initialization?**

Data generation is resource-intensive and time-consuming:
- Synthetic data generation (10-15 minutes)
- Knowledge base indexing (5-10 minutes)
- Database population (2-3 minutes)

**Benefits:**
- ✅ Faster infrastructure deployment
- ✅ Reliable initialization after all services are ready
- ✅ Independent scaling of data vs. compute
- ✅ Easier debugging and retry logic

**Implementation:**
- Terraform `null_resource` triggers data initialization
- Runs as background process after deployment
- Stores progress in S3 for monitoring
- Can be re-run independently of infrastructure

## 🎯 Agent Capabilities

### Risk Assessment
- **Predictive Scoring**: 0-100 attrition probability
- **Time-to-Event**: Estimated months until potential departure
- **Risk Segmentation**: Low/Medium/High/Critical categories

### Intervention Planning
- **Compensation Analysis**: Market rate comparisons
- **Career Development**: Personalized growth recommendations
- **Work-Life Balance**: Overtime and flexibility insights
- **Manager Actions**: Leadership development suggestions

### Intelligence Sources
- **Internal Data**: Performance, engagement, compensation
- **External Data**: Market salaries, industry trends
- **Behavioral Signals**: Communication patterns, sentiment
- **Qualitative Insights**: Exit interviews, feedback themes

## 📈 Success Metrics

### Technical Performance
- **Prediction Accuracy**: >80% for high-risk identification
- **Response Time**: <30 seconds per analysis
- **Data Freshness**: <24 hours for market intelligence

### Business Impact
- **Early Intervention**: >70% of at-risk employees identified
- **Retention Improvement**: 15-25% reduction in voluntary turnover
- **HR Efficiency**: 50% reduction in manual analysis time

## 🔒 Security & Compliance

- **Data Protection**: PII encryption and access controls
- **Audit Logging**: All agent actions tracked
- **Compliance**: GDPR/CCPA adherence
- **Model Governance**: Bias detection and explainability

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.</content>
<parameter name="filePath">/Users/ncgiri/bedrock-agentic-ai/hr-attrition-agent/README.md