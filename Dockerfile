FROM python:3.12-slim AS build
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
COPY src ./src
RUN pip install --no-deps .

FROM python:3.12-slim
RUN useradd --create-home --uid 10001 promptbook
WORKDIR /app
COPY --from=build /app/.venv /app/.venv
ENV PATH="/app/.venv/bin:$PATH" PROMPTBOOK_DB=/data/promptbook.db
RUN mkdir -p /data && chown promptbook /data
USER promptbook
VOLUME ["/data"]
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD ["promptbook", "healthcheck"]
ENTRYPOINT ["promptbook"]
CMD ["--help"]
