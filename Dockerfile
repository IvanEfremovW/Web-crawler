# syntax=docker/dockerfile:1
FROM python:3.13-slim AS builder
RUN --mount=type=cache,target=/root/.cache/pip pip install uv
WORKDIR /app
COPY pyproject.toml README.md uv.lock ./
COPY src/ ./src/
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev

FROM python:3.13-slim
WORKDIR /app
COPY --from=builder /app/.venv /app/.venv
COPY src/ /app/src/
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH="/app/src"
EXPOSE 8000
CMD ["tg-crawler", "serve", "--host", "0.0.0.0", "--port", "8000"]
