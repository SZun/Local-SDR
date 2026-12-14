FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PATH="/app/.venv/bin:$PATH"
RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get upgrade -y --no-install-recommends \
    && apt-get install -y --no-install-recommends libstdc++6 \
    && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY alembic.ini ./
COPY db db
COPY scripts scripts
COPY web/static/directory.json web/static/directory.json
COPY web/static/cities.json web/static/cities.json
COPY web/src/lib/search.graphql web/src/lib/search.graphql
COPY services services
USER 65532:65532
CMD ["sh","scripts/serve.sh"]
