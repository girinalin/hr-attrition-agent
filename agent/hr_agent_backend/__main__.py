"""Entrypoint: python -m hr_agent_backend"""

import uvicorn

from hr_agent_backend.server import create_app
from hr_agent_backend.settings import settings

uvicorn.run(
    create_app(),
    host=settings.host,
    port=settings.port,
    log_level=settings.log_level.lower(),
)
