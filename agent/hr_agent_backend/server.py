"""FastAPI application — AgentCore-compatible /invocations endpoint."""

import time
from datetime import datetime

import structlog
from fastapi import FastAPI, HTTPException
from langchain_core.messages import HumanMessage

from hr_agent_backend.agent import create_agent
from hr_agent_backend.settings import settings

logger = structlog.get_logger()


def create_app() -> FastAPI:
    app = FastAPI(
        title="HR Attrition Strategist Agent",
        version="1.0.0",
        description="LangGraph ReAct agent on AgentCore Runtime",
    )

    @app.get("/ping")
    async def ping():
        """Container health check."""
        return {"status": "Healthy", "time_of_last_update": int(time.time())}

    @app.post("/invocations")
    async def invocations(request: dict):
        """AgentCore-compatible invocation endpoint."""
        input_data = request.get("input", request)
        prompt          = input_data.get("prompt", "")
        conversation_id = input_data.get("conversation_id", "default")
        user_id         = input_data.get("user_id", "hr-user")
        streaming       = input_data.get("streaming", False)

        if not prompt:
            raise HTTPException(status_code=400, detail="prompt is required in input")

        logger.info(
            "Invocation received",
            user_id=user_id,
            session_id=conversation_id,
            streaming=streaming,
        )

        try:
            agent, memory_client = await create_agent(
                actor_id=user_id, session_id=conversation_id
            )

            if streaming:
                chunks = []
                async for event in agent.astream_events(
                    {"messages": [HumanMessage(content=prompt)]}, version="v2"
                ):
                    kind = event.get("event", "")
                    if kind == "on_chat_model_stream":
                        token = event["data"]["chunk"].content
                        if token:
                            chunks.append({"type": "token", "text": token})
                    elif kind == "on_tool_start":
                        chunks.append({"type": "tool_start", "tool": event["name"]})
                    elif kind == "on_tool_end":
                        chunks.append({"type": "tool_end", "tool": event["name"]})

                answer = "".join(c["text"] for c in chunks if c["type"] == "token")
                _save_to_memory(memory_client, user_id, conversation_id, prompt, answer)
                return {"output": {"message": answer, "chunks": chunks, "timestamp": datetime.now().isoformat()}}

            else:
                response = await agent.ainvoke({"messages": [HumanMessage(content=prompt)]})
                answer = response["messages"][-1].content
                _save_to_memory(memory_client, user_id, conversation_id, prompt, answer)
                return {"output": {"message": answer, "timestamp": datetime.now().isoformat()}}

        except Exception as e:
            logger.error("Invocation failed", error=str(e), exc_info=True)
            raise HTTPException(status_code=500, detail=f"Agent error: {str(e)}")

    return app


def _save_to_memory(memory_client, user_id, session_id, prompt, answer):
    if not memory_client or not settings.memory_id:
        return
    try:
        memory_client.create_event(
            memory_id=settings.memory_id,
            actor_id=user_id,
            session_id=session_id,
            messages=[(prompt, "USER"), (answer, "ASSISTANT")],
        )
    except Exception as e:
        logger.warning("Memory save failed", error=str(e))
