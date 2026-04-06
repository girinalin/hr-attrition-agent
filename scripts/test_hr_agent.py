#!/usr/bin/env python3
"""HR Attrition Agent — 5 scenario test suite."""

import json
import sys
import urllib.parse
import uuid

import boto3
import requests

SCENARIOS = [
    {
        "name": "1. Employee Risk Review",
        "prompt": "What is the attrition risk for employee EMP0001? Give me their full profile, ML risk score, sentiment, and recommendations.",
        "employee_context": "EMP0001",
    },
    {
        "name": "2. Department Hotspot",
        "prompt": "Which department has the highest attrition risk this quarter? Compare all departments.",
        "employee_context": None,
    },
    {
        "name": "3. Retention Planning",
        "prompt": "What retention actions should I take for EMP0001 this week?",
        "employee_context": "EMP0001",
    },
    {
        "name": "4. Memory Continuity",
        "prompt": "What interventions have we discussed in previous sessions for EMP0001?",
        "employee_context": "EMP0001",
    },
    {
        "name": "5. Policy Lookup",
        "prompt": "What is our policy on counter-offers? What are the approval limits?",
        "employee_context": None,
    },
]


def _get_token(region: str) -> str:
    """Fetch Cognito client_credentials token from SSM."""
    ssm = boto3.client("ssm", region_name=region)
    sm  = boto3.client("secretsmanager", region_name=region)

    token_url   = ssm.get_parameter(Name="/hr-agent/cognito_token_url",  WithDecryption=True)["Parameter"]["Value"]
    client_id   = ssm.get_parameter(Name="/hr-agent/cognito_client_id",  WithDecryption=True)["Parameter"]["Value"]
    secret      = sm.get_secret_value(SecretId="hr_agent_cognito_client_secret")["SecretString"]

    resp = requests.post(
        token_url,
        data={"grant_type": "client_credentials", "client_id": client_id, "client_secret": secret},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=20,
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


def invoke(token: str, arn: str, region: str, prompt: str, conversation_id: str) -> str:
    escaped = urllib.parse.quote(arn, safe="")
    url = f"https://bedrock-agentcore.{region}.amazonaws.com/runtimes/{escaped}/invocations?qualifier=DEFAULT"
    response = requests.post(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "X-Amzn-Bedrock-AgentCore-Runtime-Session-Id": conversation_id,
        },
        json={"input": {"prompt": prompt, "conversation_id": conversation_id, "user_id": "hr-test-user"}},
        timeout=180,
    )
    response.raise_for_status()
    result = response.json()
    return result.get("output", {}).get("message", str(result))


def main():
    if len(sys.argv) < 2:
        print("Usage: python test_hr_agent.py <agent_runtime_arn>")
        sys.exit(1)

    arn    = sys.argv[1]
    region = arn.split(":")[3]

    print("🔑 Fetching Cognito token...")
    token = _get_token(region)

    # Use a shared conversation_id so scenario 4 can recall scenario 3
    conversation_id = str(uuid.uuid4())
    passed, failed = 0, 0

    for scenario in SCENARIOS:
        print(f"\n{'='*60}")
        print(f"  {scenario['name']}")
        print(f"{'='*60}")
        print(f"  Prompt: {scenario['prompt']}\n")

        try:
            answer = invoke(token, arn, region, scenario["prompt"], conversation_id)
            print(f"  Response:\n{answer}\n")
            passed += 1
        except Exception as e:
            print(f"  ❌ FAILED: {e}\n")
            failed += 1

    print(f"\n{'='*60}")
    print(f"  Results: {passed} passed, {failed} failed")
    print(f"{'='*60}")
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
