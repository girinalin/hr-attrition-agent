# Use ARM64 Python 3.11 base image with uv pre-installed
FROM --platform=linux/arm64 ghcr.io/astral-sh/uv:python3.11-bookworm-slim

WORKDIR /app

# Configure uv: install globally, compile bytecode for faster startup
ENV UV_PROJECT_ENVIRONMENT="/usr/local/"
ENV UV_COMPILE_BYTECODE=1

# Install dependencies first (cached layer — only invalidated when pyproject.toml/uv.lock change)
COPY pyproject.toml uv.lock ./
RUN uv sync --no-dev --no-install-local

# Copy and install the package itself
COPY hr_agent_backend ./hr_agent_backend
RUN uv sync --no-dev

# Non-root user
RUN groupadd -r appuser && useradd -r -g appuser appuser
RUN chown -R appuser:appuser /app
USER appuser

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8080/ping || exit 1

CMD ["python", "-m", "hr_agent_backend"]
