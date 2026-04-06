"""Stub rotation Lambda — Cognito client secret is rotated via Cognito, not Secrets Manager."""


def lambda_handler(event, context):
    return {"status": "ok"}
