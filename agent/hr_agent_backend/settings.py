"""Application settings — reads config from SSM Parameter Store at runtime."""

import os
import boto3
import structlog

logger = structlog.get_logger()

_AWS_REGION = os.getenv("AWS_REGION", "us-east-1")


def _ssm(name: str) -> str | None:
    try:
        client = boto3.client("ssm", region_name=_AWS_REGION)
        return client.get_parameter(Name=name, WithDecryption=True)["Parameter"]["Value"]
    except Exception as e:
        logger.warning("SSM parameter not found", name=name, error=str(e))
        return None


class Settings:
    aws_region: str = _AWS_REGION

    # Read from SSM at import time — mirrors reference project pattern
    memory_id: str | None           = _ssm("/hr-agent/memory_id")
    gateway_url: str | None         = _ssm("/hr-agent/gateway_url")
    cognito_client_id: str | None   = _ssm("/hr-agent/cognito_client_id")
    cognito_token_url: str | None   = _ssm("/hr-agent/cognito_token_url")
    guardrail_id: str | None        = _ssm("/hr-agent/guardrail_id")
    data_bucket: str | None         = _ssm("/hr-agent/data_bucket")
    results_bucket: str | None      = _ssm("/hr-agent/results_bucket")

    # Secret name is stable — the value is fetched at call time in gateway.py
    cognito_secret_name: str = "hr_agent_cognito_client_secret"

    # Model
    default_model: str = os.getenv("DEFAULT_MODEL", "amazon.nova-pro-v1:0")

    # Server
    host: str = "0.0.0.0"  # nosec B104
    port: int = 8080
    log_level: str = os.getenv("LOG_LEVEL", "INFO")


settings = Settings()
