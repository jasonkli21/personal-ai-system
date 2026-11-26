FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.11.13 /uv /usr/local/bin/uv

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080 \
    UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app
COPY pyproject.toml uv.lock LICENSE ./
RUN uv sync --locked --only-group build --no-install-project
COPY src ./src
RUN uv sync --locked --no-dev --group build --no-editable --no-build-isolation

RUN groupadd --gid 10001 pas && useradd --uid 10001 --gid pas --no-create-home pas
USER 10001:10001

CMD ["sh", "-c", "exec uvicorn personal_ai.main:app --host 0.0.0.0 --port ${PORT}"]
