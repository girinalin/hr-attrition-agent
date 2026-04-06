"""Lambda handlers for HR tools — one function per tool (gateway sends params only, no tool name)."""

import json
import os
import boto3
from decimal import Decimal

EMPLOYEES_TABLE = os.getenv("EMPLOYEES_TABLE")
KB_ID           = os.getenv("KB_ID")
AWS_REGION      = os.getenv("AWS_REGION", "us-east-1")

dynamodb = boto3.resource("dynamodb")


class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)


def _json(obj):
    return json.loads(json.dumps(obj, cls=DecimalEncoder))


def get_employee_profile(event, context):
    """Get employee profile by ID."""
    employee_id = event.get("employee_id")
    table = dynamodb.Table(EMPLOYEES_TABLE)
    response = table.get_item(Key={"employee_id": employee_id})
    item = response.get("Item")
    if not item:
        return {"error": f"Employee {employee_id} not found"}
    return _json(item)


def list_high_risk_employees(event, context):
    """List employees with Attrition=Yes."""
    limit = int(event.get("limit", 10))
    table = dynamodb.Table(EMPLOYEES_TABLE)
    response = table.scan(
        FilterExpression="Attrition = :val",
        ExpressionAttributeValues={":val": "Yes"},
        Limit=limit,
    )
    items = response.get("Items", [])
    return {"employees": _json(items), "count": len(items)}


def get_department_summary(event, context):
    """Get attrition statistics for a department."""
    department = event.get("department")
    table = dynamodb.Table(EMPLOYEES_TABLE)
    response = table.scan(
        FilterExpression="Department = :dept",
        ExpressionAttributeValues={":dept": department},
    )
    items = response.get("Items", [])
    if not items:
        return {"error": f"No employees found in {department}"}

    attrition    = sum(1 for e in items if e.get("Attrition") == "Yes")
    avg_sat      = sum(float(e.get("JobSatisfaction", 0)) for e in items) / len(items)
    avg_wlb      = sum(float(e.get("WorkLifeBalance", 0)) for e in items) / len(items)
    overtime_pct = sum(1 for e in items if e.get("OverTime") == "Yes") / len(items) * 100

    return {
        "department":          department,
        "total_employees":     len(items),
        "attrition_count":     attrition,
        "attrition_rate_pct":  round(attrition / len(items) * 100, 1),
        "avg_job_satisfaction": round(avg_sat, 2),
        "avg_work_life_balance": round(avg_wlb, 2),
        "overtime_percentage": round(overtime_pct, 1),
    }


def search_hr_policies(event, context):
    """Search HR Policy Manual via Bedrock Knowledge Base."""
    query = event.get("query", "")
    if not KB_ID:
        return {"error": "KB_ID not configured"}
    bedrock = boto3.client("bedrock-agent-runtime", region_name=AWS_REGION)
    response = bedrock.retrieve(
        knowledgeBaseId=KB_ID,
        retrievalQuery={"text": query},
        retrievalConfiguration={"vectorSearchConfiguration": {"numberOfResults": 3}},
    )
    results = [
        {
            "content": r["content"]["text"],
            "score":   r.get("score", 0),
            "source":  r.get("location", {}).get("s3Location", {}).get("uri", ""),
        }
        for r in response.get("retrievalResults", [])
    ]
    return {"results": results, "query": query}
