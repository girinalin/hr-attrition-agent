#!/usr/bin/env python3
"""Initialize HR data — loads employees into DynamoDB and synthetic data into S3."""

import json
import os
import random
import time
from datetime import datetime, timedelta
from decimal import Decimal

import boto3
import numpy as np
from faker import Faker

fake = Faker()

AWS_REGION      = os.getenv("AWS_REGION", "us-east-1")
DATA_BUCKET     = os.getenv("DATA_BUCKET")
RESULTS_BUCKET  = os.getenv("RESULTS_BUCKET")
EMPLOYEES_TABLE = os.getenv("EMPLOYEES_TABLE")
KB_BUCKET       = os.getenv("KB_BUCKET")

dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
s3       = boto3.client("s3", region_name=AWS_REGION)


def generate_employees(n=1470):
    print(f"Generating {n} employees...")
    np.random.seed(42)
    employees = []
    for i in range(1, n + 1):
        emp = {
            "employee_id":              f"EMP{i:04d}",
            "Age":                      int(np.clip(int(np.random.normal(37, 9)), 18, 65)),
            "Gender":                   random.choice(["Male", "Female"]),
            "MaritalStatus":            random.choice(["Single", "Married", "Divorced"]),
            "Education":                random.randint(1, 5),
            "EducationField":           random.choice(["Life Sciences", "Medical", "Marketing", "Technical Degree", "Human Resources", "Other"]),
            "Department":               random.choice(["Sales", "Research & Development", "Human Resources"]),
            "JobRole":                  random.choice(["Sales Executive", "Research Scientist", "Laboratory Technician", "Manufacturing Director", "Healthcare Representative", "Manager", "Sales Representative", "Research Director", "Human Resources"]),
            "JobLevel":                 random.randint(1, 5),
            "BusinessTravel":           random.choice(["Travel_Rarely", "Travel_Frequently", "Non-Travel"]),
            "MonthlyIncome":            int(np.clip(int(np.random.normal(6500, 2500)), 1000, 20000)),
            "PercentSalaryHike":        random.randint(11, 25),
            "StockOptionLevel":         random.randint(0, 3),
            "TotalWorkingYears":        int(np.clip(int(np.random.exponential(8)), 0, 40)),
            "YearsAtCompany":           int(np.clip(int(np.random.exponential(5)), 0, 40)),
            "YearsInCurrentRole":       int(np.clip(int(np.random.exponential(3)), 0, 18)),
            "YearsSinceLastPromotion":  int(np.clip(int(np.random.exponential(2)), 0, 15)),
            "YearsWithCurrManager":     int(np.clip(int(np.random.exponential(3)), 0, 17)),
            "JobSatisfaction":          random.randint(1, 4),
            "EnvironmentSatisfaction":  random.randint(1, 4),
            "WorkLifeBalance":          random.randint(1, 4),
            "RelationshipSatisfaction": random.randint(1, 4),
            "PerformanceRating":        random.choice([3, 4]),
            "TrainingTimesLastYear":    random.randint(0, 6),
            "OverTime":                 random.choice(["Yes", "No"]),
            "DistanceFromHome":         int(np.clip(int(np.random.exponential(9)), 1, 29)),
            "Attrition":                "Yes" if random.random() < 0.16 else "No",
            "NumCompaniesWorked":       random.randint(0, 9),
        }
        employees.append(emp)
    return employees


def load_to_dynamodb(employees):
    print("Loading employees into DynamoDB...")
    table = dynamodb.Table(EMPLOYEES_TABLE)
    with table.batch_writer() as batch:
        for emp in employees:
            item = {k: Decimal(str(v)) if isinstance(v, (int, float)) else v for k, v in emp.items()}
            batch.put_item(Item=item)
    print(f"✅ Loaded {len(employees)} employees")


def generate_communication_logs(employees):
    print("Generating communication logs...")
    logs = []
    base_date = datetime.now() - timedelta(days=365)
    positive = ["Great work on the project!", "Really enjoying the team collaboration", "Thanks for the help!"]
    neutral  = ["Working late again tonight", "Can we schedule a quick sync?", "Need to discuss the timeline"]
    negative = ["Feeling overwhelmed with the workload", "This deadline is really tight", "Not sure I can keep up this pace"]

    for emp in employees[:300]:
        for i in range(random.randint(5, 20)):
            trend = (1 - i / 20) if emp["Attrition"] == "Yes" else 0.6
            if trend > 0.7:
                msg, sentiment = random.choice(positive), "positive"
            elif trend > 0.4:
                msg, sentiment = random.choice(neutral), "neutral"
            else:
                msg, sentiment = random.choice(negative), "negative"

            signals = []
            if "overwhelmed" in msg or "pace" in msg: signals.append("fatigue")
            if "deadline" in msg: signals.append("stress")
            if "team" in msg or "help" in msg: signals.append("collaboration")

            logs.append({
                "employee_id": emp["employee_id"],
                "message": msg,
                "sentiment": sentiment,
                "timestamp": (base_date + timedelta(days=i * 18)).isoformat(),
                "channel": random.choice(["general", "random", "project-updates"]),
                "engagement_signals": signals,
            })

    s3.put_object(
        Bucket=DATA_BUCKET,
        Key="synthetic/communication-logs.json",
        Body=json.dumps(logs, indent=2),
        ContentType="application/json"
    )
    print(f"✅ Generated {len(logs)} communication logs → S3")
    return logs


def generate_exit_interviews(employees):
    print("Generating exit interviews...")
    reasons = [
        "Seeking better work-life balance",
        "Limited career growth opportunities",
        "Compensation not competitive",
        "Burnout from excessive overtime",
        "Found better opportunity elsewhere",
        "Company culture misalignment",
    ]
    interviews = []
    for emp in employees:
        if emp["Attrition"] != "Yes":
            continue
        reason = random.choice(reasons)
        interviews.append({
            "employee_id": emp["employee_id"],
            "interview_date": (datetime.now() - timedelta(days=random.randint(30, 365))).date().isoformat(),
            "interviewer": fake.name(),
            "exit_reason": reason,
            "sentiment_score": round(random.uniform(-0.8, -0.2), 2),
            "key_themes": random.sample(["work_life_balance", "career_growth", "compensation", "workload", "management"], 3),
        })

    s3.put_object(
        Bucket=DATA_BUCKET,
        Key="synthetic/exit-interviews.json",
        Body=json.dumps(interviews, indent=2, default=str),
        ContentType="application/json"
    )
    print(f"✅ Generated {len(interviews)} exit interviews → S3")


def upload_hr_policy():
    print("Uploading HR policy document...")
    policy_path = os.path.join(os.path.dirname(__file__), "../data/policies/hr-policy-manual.md")
    if os.path.exists(policy_path):
        with open(policy_path, "r") as f:
            content = f.read()
        s3.put_object(
            Bucket=KB_BUCKET,
            Key="policies/hr-policy-manual.md",
            Body=content,
            ContentType="text/markdown"
        )
        print("✅ HR policy uploaded → S3")
    else:
        print("⚠️  HR policy file not found, skipping")


def main():
    start = time.time()
    print("🚀 Starting HR Data Initialization")
    print("=" * 50)

    employees = generate_employees()
    load_to_dynamodb(employees)
    generate_communication_logs(employees)
    generate_exit_interviews(employees)
    upload_hr_policy()

    print(f"\n🎉 Completed in {round(time.time() - start, 1)}s")
    print(f"   👥 {len(employees)} employees in DynamoDB")
    print(f"   📦 Data bucket: {DATA_BUCKET}")


if __name__ == "__main__":
    main()
