"""FastAPI backend — proxy to AgentCore Runtime with SSE streaming support."""

import json
import os
import urllib.parse
import uuid
from typing import AsyncGenerator

import boto3
import requests
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

# ── Config from SSM ───────────────────────────────────────────────────────────

_AWS_REGION = os.getenv("AWS_REGION", "us-east-1")


def _ssm(name: str) -> str:
    return boto3.client("ssm", region_name=_AWS_REGION).get_parameter(
        Name=name, WithDecryption=True
    )["Parameter"]["Value"]


# Load all config from SSM at startup — matches agent container pattern
AGENT_RUNTIME_ARN    = _ssm("/hr-agent/agent_runtime_arn")
COGNITO_TOKEN_URL    = _ssm("/hr-agent/cognito_token_url")
COGNITO_CLIENT_ID    = _ssm("/hr-agent/cognito_client_id")
COGNITO_SECRET_NAME  = "hr_agent_cognito_client_secret"
FRONTEND_ORIGIN      = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")

# ── Auth ──────────────────────────────────────────────────────────────────────

def _get_token() -> str:
    """Fetch a short-lived Cognito client_credentials token."""
    secret = boto3.client("secretsmanager", region_name=_AWS_REGION).get_secret_value(
        SecretId=COGNITO_SECRET_NAME
    )["SecretString"]
    resp = requests.post(
        COGNITO_TOKEN_URL,
        data={
            "grant_type": "client_credentials",
            "client_id": COGNITO_CLIENT_ID,
            "client_secret": secret,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=20,
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


# ── Helpers ───────────────────────────────────────────────────────────────────

def _agentcore_url() -> str:
    escaped = urllib.parse.quote(AGENT_RUNTIME_ARN, safe="")
    return f"https://bedrock-agentcore.{_AWS_REGION}.amazonaws.com/runtimes/{escaped}/invocations?qualifier=DEFAULT"


def _headers(conversation_id: str) -> dict:
    return {
        "Authorization": f"Bearer {_get_token()}",
        "Content-Type": "application/json",
        "X-Amzn-Bedrock-AgentCore-Runtime-Session-Id": conversation_id,
    }


def _payload(prompt: str, conversation_id: str, user_id: str, streaming: bool) -> dict:
    return {
        "input": {
            "prompt": prompt,
            "conversation_id": conversation_id,
            "user_id": user_id,
            "streaming": streaming,
        }
    }


# ── App ───────────────────────────────────────────────────────────────────────

app = FastAPI(title="HR Attrition Agent Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    prompt: str
    conversation_id: str | None = None
    user_id: str | None = None
    streaming: bool = False


@app.get("/ping")
def ping():
    return {"status": "healthy"}


@app.post("/api/chat")
def chat(request: ChatRequest):
    conversation_id = request.conversation_id or str(uuid.uuid4())
    user_id = request.user_id or "hr-user"

    response = requests.post(
        _agentcore_url(),
        headers=_headers(conversation_id),
        json=_payload(request.prompt, conversation_id, user_id, streaming=False),
        timeout=120,
    )
    if response.status_code != 200:
        raise HTTPException(status_code=response.status_code, detail=response.text)

    result = response.json()
    return {
        "response": result.get("output", {}).get("message", "No response"),
        "conversation_id": conversation_id,
        "status": "success",
    }


@app.post("/api/chat/stream")
async def chat_stream(request: ChatRequest):
    conversation_id = request.conversation_id or str(uuid.uuid4())
    user_id = request.user_id or "hr-user"

    async def event_stream() -> AsyncGenerator[str, None]:
        try:
            response = requests.post(
                _agentcore_url(),
                headers=_headers(conversation_id),
                json=_payload(request.prompt, conversation_id, user_id, streaming=True),
                timeout=180,
            )
            if response.status_code != 200:
                yield f"data: {json.dumps({'type': 'error', 'text': response.text})}\n\n"
                return

            chunks = response.json().get("output", {}).get("chunks", [])
            for chunk in chunks:
                yield f"data: {json.dumps(chunk)}\n\n"
            yield f"data: {json.dumps({'type': 'done', 'conversation_id': conversation_id})}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'text': str(e)})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
