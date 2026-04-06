"""AgentCore Memory tools."""

import json
from datetime import datetime

import structlog
from bedrock_agentcore.memory import MemoryClient
from langchain_core.tools import tool

from hr_agent_backend.settings import settings

logger = structlog.get_logger()


def get_memory_tools(memory_id: str, actor_id: str, session_id: str):
    """Return (tools_list, memory_client) for the given session."""
    memory_client = MemoryClient(region_name=settings.aws_region)

    @tool
    def recall_previous_sessions(query: str = "HR interventions and employee analyses") -> str:
        """
        Recall previous HR conversations, interventions, and outcomes for this user.
        Provide a query describing what you want to remember (e.g. 'EMP0001 retention actions').
        Use at the start of retention planning conversations for continuity.
        """
        try:
            records = memory_client.retrieve_memories(
                memory_id=memory_id,
                namespace=f"{actor_id}/{session_id}",
                query=query,
                actor_id=actor_id,
                top_k=5,
            )
            if not records:
                return "No previous session data found."
            return f"Previous context: {json.dumps(records, default=str)}"
        except Exception as e:
            logger.warning("recall_previous_sessions failed", error=str(e))
            return f"No previous session data available: {str(e)}"

    @tool
    def save_intervention(employee_id: str, intervention_note: str) -> str:
        """
        Save a free-text note about an HR intervention or outcome for an employee.
        Example: 'Offered 15% retention bonus to EMP0001 on 2025-07-10, employee accepted.'
        Use after completing a retention action or analysis to maintain continuity.
        """
        try:
            note = f"[{datetime.now().strftime('%Y-%m-%d')}] {employee_id}: {intervention_note}"
            memory_client.create_event(
                memory_id=memory_id,
                actor_id=actor_id,
                session_id=session_id,
                messages=[(note, "ASSISTANT")],
            )
            return f"Intervention saved: {note}"
        except Exception as e:
            logger.error("save_intervention failed", employee_id=employee_id, error=str(e))
            return f"Failed to save intervention: {str(e)}"

    return [recall_previous_sessions, save_intervention], memory_client
