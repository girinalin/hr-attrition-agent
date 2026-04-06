"""AgentCore Gateway MCP tools — follows reference project pattern exactly."""

import logging
import boto3
import requests as http_requests
from langchain_core.tools import tool

from hr_agent_backend.settings import settings

logger = logging.getLogger(__name__)

try:
    from mcp import ClientSession
    from mcp.client.streamable_http import streamablehttp_client
    _MCP_AVAILABLE = True
except ImportError:
    _MCP_AVAILABLE = False


def _get_gateway_token() -> str | None:
    """Fetch Cognito client_credentials token."""
    if not all([settings.cognito_token_url, settings.cognito_client_id, settings.cognito_secret_name]):
        return None
    try:
        secret = boto3.client("secretsmanager", region_name=settings.aws_region).get_secret_value(
            SecretId=settings.cognito_secret_name
        )["SecretString"]
        resp = http_requests.post(
            settings.cognito_token_url,
            data={
                "grant_type": "client_credentials",
                "client_id": settings.cognito_client_id,
                "client_secret": secret,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=20,
        )
        resp.raise_for_status()
        return resp.json().get("access_token")
    except Exception as e:
        logger.error(f"Failed to fetch gateway token: {e}")
        return None


async def _call_mcp(tool_name: str, params: dict) -> str:
    """Open a fresh MCP session and call one tool — discovers prefixed tool name."""
    token = _get_gateway_token()
    if not token:
        return f"Gateway authentication failed — {tool_name} unavailable."
    result_text = None
    try:
        async with streamablehttp_client(
            settings.gateway_url, headers={"Authorization": f"Bearer {token}"}
        ) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools_list = await session.list_tools()
                actual_name = next(
                    (t.name for t in tools_list.tools if tool_name in t.name),
                    None
                )
                if not actual_name:
                    return f"Tool {tool_name} not found in gateway."
                result = await session.call_tool(actual_name, params)
                if hasattr(result, "content") and result.content:
                    if isinstance(result.content, list):
                        result_text = "\n".join(
                            item.text if hasattr(item, "text") else str(item)
                            for item in result.content
                        )
                    else:
                        result_text = str(result.content)
                else:
                    result_text = str(result)
    except BaseException as exc:
        # anyio TaskGroup wraps errors in ExceptionGroup on session teardown
        # If we already captured result_text the call succeeded — return it
        if result_text is not None:
            return result_text
        # Unwrap ExceptionGroup to get the real error
        real_exc = exc
        if hasattr(exc, "exceptions") and exc.exceptions:
            real_exc = exc.exceptions[0]
            if hasattr(real_exc, "exceptions") and real_exc.exceptions:
                real_exc = real_exc.exceptions[0]
        logger.error(f"Gateway tool call failed tool={tool_name} error={real_exc}")
        return f"Gateway tool error: {real_exc}"
    return result_text or "No response"


async def get_gateway_tools() -> list:
    """Return gateway tools — each opens its own MCP session per call."""
    if not _MCP_AVAILABLE or not settings.gateway_url:
        logger.warning("Gateway not available — skipping MCP tools")
        return []

    @tool
    async def get_employee_profile(employee_id: str) -> str:
        """Get comprehensive employee profile from DynamoDB by employee ID (e.g. EMP0001)."""
        return await _call_mcp("get_employee_profile", {"employee_id": employee_id})

    @tool
    async def list_high_risk_employees(limit: str = "10") -> str:
        """List employees with Attrition=Yes. Use to find department hotspots."""
        return await _call_mcp("list_high_risk_employees", {"limit": limit})

    @tool
    async def get_department_summary(department: str) -> str:
        """Get attrition statistics for a department: Sales, Research & Development, or Human Resources."""
        return await _call_mcp("get_department_summary", {"department": department})

    @tool
    async def search_hr_policies(query: str) -> str:
        """Search the HR Policy Manual. Use for counter-offer policy, retention bonuses, PIP process, compensation review, exit interviews."""
        return await _call_mcp("search_hr_policies", {"query": query})

    return [get_employee_profile, list_high_risk_employees, get_department_summary, search_hr_policies]
