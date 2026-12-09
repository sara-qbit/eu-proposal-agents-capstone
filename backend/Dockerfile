# Backend image (ticket 25): FastAPI + LangGraph on Python 3.12, built with uv from uv.lock.
# No secrets inside: settings come from the environment at run time (compose.yaml's env_file);
# .dockerignore keeps .env, the local database and backend/private out of the build context.

# uv publishes its pinned versions only as a bare binary image or on Debian trixie, so the build
# stage is the same bookworm Python as the run stage, with the pinned uv binary copied in.
FROM python:3.12-slim-bookworm AS build
COPY --from=ghcr.io/astral-sh/uv:0.12.18 /uv /uvx /bin/
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=0
WORKDIR /app
# dependencies first: this layer is reused until uv.lock changes
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src ./src
RUN uv sync --frozen --no-dev

FROM python:3.12-slim-bookworm
# app.config finds prompts/ and private/ next to src/ (BACKEND_DIR = parents[2] of config.py), so
# the layout stays /app/... and the project stays an editable install (never --no-editable).
# The code stays owned by root: the app user can read it, not change it.
WORKDIR /app
RUN useradd --create-home --uid 10001 app
COPY --from=build /app /app
COPY prompts ./prompts
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
USER app
EXPOSE 8000
# 200 when the database answers; 503 when it is down (see /api/health)
HEALTHCHECK --interval=10s --timeout=5s --start-period=30s --retries=5 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4)"]
CMD ["uvicorn", "app.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
