#!/usr/bin/env python3
"""
HR Data Collection Service

This service collects HR data from various sources including:
- HRIS systems (Workday, ADP, SAP SuccessFactors)
- Employee databases
- Survey platforms (Qualtrics, SurveyMonkey)
- Communication platforms (Slack, Microsoft Teams)
- Performance management systems
- File uploads (CSV, Excel, JSON)

Usage: python collect-hr-data.py --source <source_type> [options]
"""

import os
import sys
import json
import pandas as pd
import requests
from datetime import datetime, timedelta
import boto3
from botocore.exceptions import ClientError
import psycopg2
from psycopg2.extras import execute_values
import logging
from typing import Dict, List, Optional, Any
import argparse
from dataclasses import dataclass
from abc import ABC, abstractmethod
import time

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# AWS clients
s3_client = boto3.client('s3')
lambda_client = boto3.client('lambda')
secrets_client = boto3.client('secretsmanager')

@dataclass
class DataSourceConfig:
    """Configuration for a data source"""
    source_type: str
    source_name: str
    credentials_secret: str
    endpoint_url: Optional[str] = None
    api_key: Optional[str] = None
    database_url: Optional[str] = None
    file_path: Optional[str] = None

class DataCollector(ABC):
    """Abstract base class for data collectors"""

    def __init__(self, config: DataSourceConfig):
        self.config = config
        self.data_bucket = os.getenv("DATA_BUCKET")
        self.raw_data_prefix = "raw-data/"

    @abstractmethod
    def collect_data(self) -> pd.DataFrame:
        """Collect data from the source"""
        pass

    @abstractmethod
    def validate_data(self, df: pd.DataFrame) -> bool:
        """Validate collected data"""
        pass

    def save_to_s3(self, df: pd.DataFrame, filename: str) -> str:
        """Save DataFrame to S3"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        s3_key = f"{self.raw_data_prefix}{self.config.source_name}/{timestamp}_{filename}"

        csv_buffer = df.to_csv(index=False)
        s3_client.put_object(
            Bucket=self.data_bucket,
            Key=s3_key,
            Body=csv_buffer,
            ContentType="text/csv",
            Metadata={
                "source": self.config.source_name,
                "collection_timestamp": datetime.now().isoformat(),
                "record_count": str(len(df))
            }
        )

        logger.info(f"Saved {len(df)} records to s3://{self.data_bucket}/{s3_key}")
        return s3_key

    def get_credentials(self) -> Dict[str, Any]:
        """Get credentials from AWS Secrets Manager"""
        try:
            response = secrets_client.get_secret_value(
                SecretId=self.config.credentials_secret
            )
            return json.loads(response['SecretString'])
        except ClientError as e:
            logger.error(f"Failed to get credentials: {e}")
            raise

class HRISCollector(DataCollector):
    """Collect data from HRIS systems like Workday, ADP"""

    def collect_data(self) -> pd.DataFrame:
        credentials = self.get_credentials()

        # Example API call to HRIS system
        headers = {
            "Authorization": f"Bearer {credentials['api_token']}",
            "Content-Type": "application/json"
        }

        # Get employee data
        employees_url = f"{self.config.endpoint_url}/employees"
        response = requests.get(employees_url, headers=headers)

        if response.status_code != 200:
            raise Exception(f"Failed to fetch employee data: {response.status_code}")

        employees = response.json()

        # Convert to DataFrame
        df = pd.DataFrame(employees)

        # Standardize column names
        column_mapping = {
            'employee_id': 'EmployeeNumber',
            'first_name': 'FirstName',
            'last_name': 'LastName',
            'hire_date': 'HireDate',
            'department': 'Department',
            'job_title': 'JobRole',
            'salary': 'MonthlyIncome',
            'manager_id': 'ManagerID'
        }

        df = df.rename(columns=column_mapping)

        return df

    def validate_data(self, df: pd.DataFrame) -> bool:
        required_columns = ['EmployeeNumber', 'Department', 'JobRole']
        return all(col in df.columns for col in required_columns)

class DatabaseCollector(DataCollector):
    """Collect data from databases"""

    def collect_data(self) -> pd.DataFrame:
        credentials = self.get_credentials()

        # Connect to database
        conn = psycopg2.connect(
            host=credentials['host'],
            port=credentials.get('port', 5432),
            database=credentials['database'],
            user=credentials['username'],
            password=credentials['password']
        )

        # Example query - adjust based on your schema
        query = """
        SELECT
            employee_id,
            first_name,
            last_name,
            hire_date,
            department,
            job_title,
            salary,
            manager_id,
            performance_rating,
            last_review_date
        FROM employees
        WHERE active = true
        """

        df = pd.read_sql_query(query, conn)
        conn.close()

        return df

    def validate_data(self, df: pd.DataFrame) -> bool:
        return len(df) > 0 and 'employee_id' in df.columns

class FileCollector(DataCollector):
    """Collect data from uploaded files"""

    def collect_data(self) -> pd.DataFrame:
        if not self.config.file_path:
            raise ValueError("File path not specified")

        # Download file from S3 if it's an S3 path
        if self.config.file_path.startswith('s3://'):
            bucket, key = self.config.file_path.replace('s3://', '').split('/', 1)
            local_file = f"/tmp/{os.path.basename(key)}"

            s3_client.download_file(bucket, key, local_file)
            file_path = local_file
        else:
            file_path = self.config.file_path

        # Determine file type and read accordingly
        if file_path.endswith('.csv'):
            df = pd.read_csv(file_path)
        elif file_path.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(file_path)
        elif file_path.endswith('.json'):
            df = pd.read_json(file_path)
        else:
            raise ValueError(f"Unsupported file format: {file_path}")

        return df

    def validate_data(self, df: pd.DataFrame) -> bool:
        return len(df) > 0

class SurveyCollector(DataCollector):
    """Collect data from survey platforms"""

    def collect_data(self) -> pd.DataFrame:
        credentials = self.get_credentials()

        # Example: Qualtrics API
        headers = {
            "X-API-TOKEN": credentials['api_token']
        }

        survey_id = credentials.get('survey_id')
        if not survey_id:
            raise ValueError("Survey ID not specified in credentials")

        url = f"https://yourorg.qualtrics.com/API/v3/surveys/{survey_id}/export-responses"

        # Start export
        export_request = {
            "format": "csv",
            "useLabels": True
        }

        response = requests.post(url, json=export_request, headers=headers)
        export_data = response.json()

        if 'result' not in export_data:
            raise Exception("Failed to start survey export")

        export_id = export_data['result']['id']

        # Wait for export to complete
        progress_url = f"{url}/{export_id}"
        while True:
            response = requests.get(progress_url, headers=headers)
            progress = response.json()

            if progress['result']['status'] == 'complete':
                break
            elif progress['result']['status'] == 'failed':
                raise Exception("Survey export failed")

            time.sleep(5)

        # Download the file
        download_url = f"{progress_url}/file"
        response = requests.get(download_url, headers=headers)

        # Save to temporary file and read
        temp_file = "/tmp/survey_responses.csv"
        with open(temp_file, 'wb') as f:
            f.write(response.content)

        df = pd.read_csv(temp_file)

        return df

    def validate_data(self, df: pd.DataFrame) -> bool:
        return len(df) > 0 and any('response' in col.lower() for col in df.columns)

class CommunicationCollector(DataCollector):
    """Collect data from communication platforms"""

    def collect_data(self) -> pd.DataFrame:
        credentials = self.get_credentials()

        # Example: Slack API
        headers = {
            "Authorization": f"Bearer {credentials['bot_token']}",
            "Content-Type": "application/json"
        }

        # Get channels
        channels_url = "https://slack.com/api/conversations.list"
        response = requests.get(channels_url, headers=headers)
        channels = response.json()

        if not channels.get('ok'):
            raise Exception(f"Failed to get channels: {channels.get('error')}")

        # Collect messages from HR-related channels
        all_messages = []

        for channel in channels['channels']:
            if any(keyword in channel['name'].lower() for keyword in ['hr', 'human-resources', 'feedback']):
                messages_url = f"https://slack.com/api/conversations.history?channel={channel['id']}&limit=1000"

                response = requests.get(messages_url, headers=headers)
                channel_messages = response.json()

                if channel_messages.get('ok'):
                    for msg in channel_messages['messages']:
                        all_messages.append({
                            'channel': channel['name'],
                            'user': msg.get('user', 'unknown'),
                            'text': msg.get('text', ''),
                            'timestamp': datetime.fromtimestamp(float(msg['ts'])).isoformat(),
                            'thread_ts': msg.get('thread_ts')
                        })

        df = pd.DataFrame(all_messages)
        return df

    def validate_data(self, df: pd.DataFrame) -> bool:
        return len(df) > 0 and 'text' in df.columns

class DataCollectionService:
    """Main data collection service"""

    def __init__(self):
        self.collectors = {
            'hris': HRISCollector,
            'database': DatabaseCollector,
            'file': FileCollector,
            'survey': SurveyCollector,
            'communication': CommunicationCollector
        }

    def collect_from_source(self, config: DataSourceConfig) -> Dict[str, Any]:
        """Collect data from a specific source"""

        logger.info(f"Starting data collection from {config.source_name} ({config.source_type})")

        try:
            # Get the appropriate collector
            collector_class = self.collectors.get(config.source_type)
            if not collector_class:
                raise ValueError(f"Unsupported source type: {config.source_type}")

            collector = collector_class(config)

            # Collect data
            df = collector.collect_data()

            # Validate data
            if not collector.validate_data(df):
                raise ValueError("Data validation failed")

            # Save to S3
            s3_key = collector.save_to_s3(df, f"{config.source_name}_data.csv")

            result = {
                "status": "success",
                "source": config.source_name,
                "record_count": len(df),
                "s3_key": s3_key,
                "collection_timestamp": datetime.now().isoformat(),
                "columns": list(df.columns)
            }

            logger.info(f"Successfully collected {len(df)} records from {config.source_name}")
            return result

        except Exception as e:
            logger.error(f"Data collection failed for {config.source_name}: {str(e)}")
            return {
                "status": "failed",
                "source": config.source_name,
                "error": str(e),
                "collection_timestamp": datetime.now().isoformat()
            }

    def collect_from_all_sources(self, sources_config: List[DataSourceConfig]) -> List[Dict[str, Any]]:
        """Collect data from all configured sources"""
        results = []

        for config in sources_config:
            result = self.collect_from_source(config)
            results.append(result)

        return results

def load_sources_config() -> List[DataSourceConfig]:
    """Load data sources configuration from environment or file"""

    # Check for config file
    config_file = os.getenv("DATA_SOURCES_CONFIG", "/app/config/data-sources.json")

    if os.path.exists(config_file):
        with open(config_file, 'r') as f:
            config_data = json.load(f)
    else:
        # Default configuration - can be overridden via environment
        config_data = [
            {
                "source_type": "hris",
                "source_name": "workday",
                "credentials_secret": "hr-data-collection/workday-api",
                "endpoint_url": os.getenv("WORKDAY_API_URL")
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

    sources = []
    for item in config_data:
        sources.append(DataSourceConfig(**item))

    return sources

def save_collection_results(results: List[Dict[str, Any]]):
    """Save collection results to S3"""

    results_bucket = os.getenv("RESULTS_BUCKET")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    results_data = {
        "collection_run": timestamp,
        "results": results,
        "summary": {
            "total_sources": len(results),
            "successful": len([r for r in results if r["status"] == "success"]),
            "failed": len([r for r in results if r["status"] == "failed"]),
            "total_records": sum(r.get("record_count", 0) for r in results if r["status"] == "success")
        }
    }

    s3_key = f"data-collection-results/{timestamp}_collection_results.json"

    s3_client.put_object(
        Bucket=results_bucket,
        Key=s3_key,
        Body=json.dumps(results_data, indent=2, default=str),
        ContentType="application/json"
    )

    logger.info(f"Saved collection results to s3://{results_bucket}/{s3_key}")

def main():
    """Main execution function"""

    parser = argparse.ArgumentParser(description="HR Data Collection Service")
    parser.add_argument("--source", help="Specific source to collect from")
    parser.add_argument("--all", action="store_true", help="Collect from all sources")
    parser.add_argument("--config", help="Path to sources configuration file")

    args = parser.parse_args()

    # Set environment variables from arguments if provided
    if args.config:
        os.environ["DATA_SOURCES_CONFIG"] = args.config

    # Initialize service
    service = DataCollectionService()

    # Load sources configuration
    sources_config = load_sources_config()

    if args.source:
        # Collect from specific source
        source_config = next((s for s in sources_config if s.source_name == args.source), None)
        if not source_config:
            logger.error(f"Source '{args.source}' not found in configuration")
            sys.exit(1)

        result = service.collect_from_source(source_config)
        results = [result]

    elif args.all:
        # Collect from all sources
        results = service.collect_from_all_sources(sources_config)

    else:
        logger.error("Must specify --source or --all")
        sys.exit(1)

    # Save results
    save_collection_results(results)

    # Print summary
    successful = len([r for r in results if r["status"] == "success"])
    failed = len([r for r in results if r["status"] == "failed"])

    logger.info(f"Data collection completed: {successful} successful, {failed} failed")

    if failed > 0:
        sys.exit(1)

if __name__ == "__main__":
    main()</content>
<parameter name="filePath">/Users/ncgiri/bedrock-agentic-ai/hr-attrition-agent/scripts/collect-hr-data.py