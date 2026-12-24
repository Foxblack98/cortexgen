FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    CORTEXGEN_WORKSPACE=/workspace

WORKDIR /app

COPY pyproject.toml README.md LICENSE ./
COPY cortexgen ./cortexgen

RUN pip install --no-cache-dir . \
    && useradd --create-home --uid 10001 cortexgen \
    && mkdir -p /workspace \
    && chown cortexgen:cortexgen /workspace

LABEL org.opencontainers.image.title="CortexGen" \
      org.opencontainers.image.description="MCP server and CLI: Markdown to book, LLM plan, JSON KB and MAP-Elites" \
      org.opencontainers.image.source="https://github.com/Foxblack98/cortexgen" \
      org.opencontainers.image.licenses="MIT" \
      io.modelcontextprotocol.server.name="io.github.foxblack98/cortexgen"

USER cortexgen
WORKDIR /workspace

ENTRYPOINT ["cortexgen", "serve"]
