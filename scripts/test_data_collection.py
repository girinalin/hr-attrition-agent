#!/usr/bin/env python3
"""
Test script for HR Data Collection Service

Usage: python test_data_collection.py [lambda|local]
"""

import json
import sys
import boto3
import requests
from rich.console import Console
from rich.table import Table

console = Console()

def test_lambda_function(lambda_arn: str):
    """Test the data collection Lambda function"""
    console.print("🧪 Testing Data Collection Lambda Function")
    console.print("=" * 50)

    lambda_client = boto3.client('lambda')

    # Test payload for collecting from all sources
    payload = {
        "test": True,
        "sources": ["sample"]
    }

    try:
        response = lambda_client.invoke(
            FunctionName=lambda_arn,
            Payload=json.dumps(payload)
        )

        if 'Payload' in response:
            result = json.loads(response['Payload'].read())
            console.print("✅ Lambda function invoked successfully")
            console.print(f"Status Code: {result.get('statusCode', 'Unknown')}")
            console.print(f"Response: {json.dumps(result.get('body', {}), indent=2)}")
        else:
            console.print("❌ No payload in response")

    except Exception as e:
        console.print(f"❌ Error invoking Lambda: {str(e)}")

def test_api_endpoint(api_url: str):
    """Test the data collection API endpoint"""
    console.print("🌐 Testing Data Collection API Endpoint")
    console.print("=" * 50)

    try:
        # Test status endpoint
        console.print("📊 Testing status endpoint...")
        response = requests.get(f"{api_url}/status")
        console.print(f"Status endpoint: {response.status_code}")
        if response.status_code == 200:
            console.print(f"Response: {json.dumps(response.json(), indent=2)}")

        # Test collection endpoint (without actually collecting)
        console.print("\n🔄 Testing collection endpoint (dry run)...")
        test_payload = {"test": True, "source": "sample"}
        response = requests.post(
            f"{api_url}/collect",
            json=test_payload,
            headers={"Content-Type": "application/json"}
        )
        console.print(f"Collection endpoint: {response.status_code}")
        if response.status_code in [200, 400]:  # 400 is expected for test data
            console.print(f"Response: {json.dumps(response.json(), indent=2)}")

    except Exception as e:
        console.print(f"❌ Error testing API: {str(e)}")

def test_local_collection():
    """Test local data collection (requires local setup)"""
    console.print("🏠 Testing Local Data Collection")
    console.print("=" * 50)

    try:
        # Import the data collection service
        sys.path.append('../scripts')
        from collect_hr_data import DataCollectionService, DataSourceConfig

        # Create a sample data source for testing
        sample_config = DataSourceConfig(
            source_type="file",
            source_name="test_sample",
            file_path="/tmp/sample.csv"  # This won't exist, but tests the framework
        )

        service = DataCollectionService()

        # Test the framework (will fail on actual collection but tests the code)
        console.print("🔧 Testing data collection framework...")
        result = service.collect_from_source(sample_config)

        if "error" in result:
            console.print("✅ Framework test completed (expected error for missing file)")
            console.print(f"Error: {result['error']}")
        else:
            console.print("✅ Framework test completed successfully")

    except ImportError:
        console.print("❌ Could not import data collection module")
        console.print("Make sure you're running from the correct directory")
    except Exception as e:
        console.print(f"❌ Error in local testing: {str(e)}")

def display_test_summary():
    """Display a summary of available tests"""
    table = Table(title="Data Collection Service Tests")
    table.add_column("Test Type", style="cyan")
    table.add_column("Description", style="white")
    table.add_column("Requirements", style="yellow")

    table.add_row(
        "Lambda Function",
        "Test the deployed Lambda function directly",
        "Deployed infrastructure with Lambda ARN"
    )
    table.add_row(
        "API Endpoint",
        "Test the API Gateway endpoints",
        "Deployed infrastructure with API URL"
    )
    table.add_row(
        "Local Collection",
        "Test data collection framework locally",
        "Python environment with dependencies"
    )

    console.print(table)

def main():
    if len(sys.argv) < 2:
        console.print("[red]❌ Error: Missing test type argument[/red]")
        console.print("\n[bold]Usage:[/bold] python test_data_collection.py <test_type>")
        console.print("\n[bold]Available test types:[/bold]")
        display_test_summary()
        console.print("\n[bold]Examples:[/bold]")
        console.print("  python test_data_collection.py lambda arn:aws:lambda:us-east-1:123456789012:function:hr-data-collection")
        console.print("  python test_data_collection.py api https://abc123.execute-api.us-east-1.amazonaws.com/prod")
        console.print("  python test_data_collection.py local")
        sys.exit(1)

    test_type = sys.argv[1].lower()

    if test_type == "lambda":
        if len(sys.argv) < 3:
            console.print("[red]❌ Error: Lambda ARN required for lambda test[/red]")
            sys.exit(1)
        lambda_arn = sys.argv[2]
        test_lambda_function(lambda_arn)

    elif test_type == "api":
        if len(sys.argv) < 3:
            console.print("[red]❌ Error: API URL required for api test[/red]")
            sys.exit(1)
        api_url = sys.argv[2]
        test_api_endpoint(api_url)

    elif test_type == "local":
        test_local_collection()

    else:
        console.print(f"[red]❌ Error: Unknown test type '{test_type}'[/red]")
        display_test_summary()
        sys.exit(1)

    console.print("\n" + "=" * 50)
    console.print("[green]✅ Data collection testing completed![/green]")

if __name__ == "__main__":
    main()