"""Local agent tools — run inside the container."""

import json
from datetime import datetime

import boto3
import structlog
from langchain_core.tools import tool

from hr_agent_backend.settings import settings

logger = structlog.get_logger()

try:
    from bedrock_agentcore.tools.code_interpreter_client import code_session
    _CODE_INTERPRETER_AVAILABLE = True
except ImportError:
    _CODE_INTERPRETER_AVAILABLE = False


@tool
def analyze_attrition_risk(employee_data: str) -> str:
    """
    Calculate attrition risk score for an employee using ML model.
    Input: JSON string with employee attributes (Age, MonthlyIncome, JobSatisfaction,
    WorkLifeBalance, YearsAtCompany, DistanceFromHome, Education, OverTime).
    Returns: risk_score (0-100), risk_category, key_factors, required_action.
    """
    try:
        import numpy as np
        from sklearn.ensemble import RandomForestClassifier
        from sklearn.preprocessing import StandardScaler
        import ast

        # Accept JSON string, Python dict string, or already-parsed dict
        if isinstance(employee_data, dict):
            emp = employee_data
        else:
            try:
                emp = json.loads(employee_data)
            except (json.JSONDecodeError, TypeError):
                try:
                    emp = ast.literal_eval(str(employee_data))
                except Exception:
                    # Last resort: try replacing single quotes
                    emp = json.loads(str(employee_data).replace("'", '"'))

        np.random.seed(42)
        n = 2000
        X_train = np.column_stack([
            np.random.normal(35, 8, n), np.random.normal(6500, 2500, n),
            np.random.randint(1, 5, n), np.random.randint(1, 5, n),
            np.random.exponential(3, n), np.random.exponential(10, n),
            np.random.randint(1, 5, n), np.random.choice([0, 1], n),
        ])
        y_train = np.random.choice([0, 1], n, p=[0.84, 0.16])
        scaler = StandardScaler()
        model = RandomForestClassifier(n_estimators=100, random_state=42)
        model.fit(scaler.fit_transform(X_train), y_train)

        features = ["Age", "MonthlyIncome", "JobSatisfaction", "WorkLifeBalance",
                    "YearsAtCompany", "DistanceFromHome", "Education", "OverTime"]
        education_map = {
            "Below College": 1, "College": 2,
            "Bachelor": 3, "Bachelor's": 3, "Bachelors": 3,
            "Master": 4, "Master's": 4, "Masters": 4,
            "Doctor": 5, "Doctor's": 5, "Doctorate": 5,
        }
        edu_raw = emp.get("Education", 3)
        edu_val = float(education_map.get(str(edu_raw), edu_raw))

        emp_vec = [[
            float(emp.get("Age", 30)), float(emp.get("MonthlyIncome", 5000)),
            float(emp.get("JobSatisfaction", 3)), float(emp.get("WorkLifeBalance", 3)),
            float(emp.get("YearsAtCompany", 2)), float(emp.get("DistanceFromHome", 10)),
            edu_val, 1.0 if emp.get("OverTime") == "Yes" else 0.0,
        ]]
        risk = model.predict_proba(scaler.transform(emp_vec))[0][1] * 100
        top_factors = sorted(
            zip(features, model.feature_importances_), key=lambda x: x[1], reverse=True
        )[:3]

        if risk >= 85:
            category, action = "Critical", "Same-day intervention. Retention package: 20% bonus + equity refresh."
        elif risk >= 70:
            category, action = "High", "Intervention within 48 hours. Assess retention bonus (10-15% salary)."
        elif risk >= 40:
            category, action = "Medium", "Stay interview within 2 weeks. Review compensation vs market."
        else:
            category, action = "Low", "Annual stay interview. Continue standard engagement."

        return json.dumps({
            "risk_score": round(risk, 1),
            "risk_category": category,
            "required_action": action,
            "key_risk_factors": [f[0] for f in top_factors],
            "policy_reference": f"HR Policy Manual Section 2.1 — {category} Risk actions",
        })
    except Exception as e:
        logger.error("analyze_attrition_risk failed", error=str(e))
        return json.dumps({"error": str(e)})


@tool
def get_employee_sentiment(employee_id: str) -> str:
    """
    Get sentiment analysis for an employee from communication logs in S3.
    Returns overall sentiment, message count, and recent engagement signals.
    """
    try:
        s3 = boto3.client("s3", region_name=settings.aws_region)
        logs = json.loads(
            s3.get_object(
                Bucket=settings.data_bucket, Key="synthetic/communication-logs.json"
            )["Body"].read()
        )
        emp_logs = [l for l in logs if l.get("employee_id") == employee_id]
        if not emp_logs:
            return json.dumps({"overall_sentiment": "no data", "message_count": 0})

        sentiments = [l.get("sentiment", "neutral") for l in emp_logs]
        counts = {s: sentiments.count(s) for s in set(sentiments)}
        dominant = max(counts, key=counts.get)
        recent_signals = list({s for l in emp_logs[-10:] for s in l.get("engagement_signals", [])})

        return json.dumps({
            "overall_sentiment": dominant,
            "message_count": len(emp_logs),
            "sentiment_breakdown": counts,
            "recent_engagement_signals": recent_signals,
            "interpretation": (
                "Employee shows signs of disengagement — monitor closely"
                if dominant == "negative"
                else "Employee appears engaged"
                if dominant == "positive"
                else "Employee sentiment is neutral"
            ),
        })
    except Exception as e:
        logger.error("get_employee_sentiment failed", employee_id=employee_id, error=str(e))
        return json.dumps({"error": str(e)})


@tool
def store_analysis_report(employee_id: str, report_data: str) -> str:
    """
    Store a completed attrition analysis report to S3 for audit and tracking.
    Input: employee_id and report_data as JSON string.
    """
    try:
        s3_key = f"reports/{employee_id}/{datetime.now().strftime('%Y%m%d_%H%M%S')}_analysis.json"
        boto3.client("s3", region_name=settings.aws_region).put_object(
            Bucket=settings.results_bucket,
            Key=s3_key,
            Body=json.dumps({
                "employee_id": employee_id,
                "report": json.loads(report_data),
                "generated_at": datetime.now().isoformat(),
                "generated_by": "HR Attrition Strategist Agent",
            }, indent=2),
            ContentType="application/json",
        )
        return f"Report stored at s3://{settings.results_bucket}/{s3_key}"
    except Exception as e:
        logger.error("store_analysis_report failed", employee_id=employee_id, error=str(e))
        return f"Error storing report: {str(e)}"


@tool
def execute_python(code: str) -> str:
    """
    Execute Python code in the AgentCore Code Interpreter sandbox.
    Use for dynamic HR analytics: attrition rates by department/age band/overtime/salary quartile.
    The sandbox has pandas and numpy available. Print results as text — no chart rendering.
    """
    if not _CODE_INTERPRETER_AVAILABLE:
        return "Code Interpreter not available in this environment."
    try:
        with code_session(settings.aws_region) as client:
            response = client.invoke("executeCode", {
                "code": code,
                "language": "python",
                "clearContext": False,
            })
        for event in response["stream"]:
            result = event.get("result", {})
            structured = result.get("structuredContent", {})
            stdout = structured.get("stdout", "")
            stderr = structured.get("stderr", "")
            if result.get("isError"):
                return f"Execution error:\n{stderr or stdout}"
            return stdout or json.dumps(result)
        return "No output."
    except Exception as e:
        logger.error("execute_python failed", error=str(e))
        return f"Code Interpreter error: {str(e)}"


local_tools = [analyze_attrition_risk, get_employee_sentiment, store_analysis_report, execute_python]
