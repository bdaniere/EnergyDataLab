FROM python:3.12.12-slim-bookworm

COPY --from=ghcr.io/astral-sh/uv:0.13.8 /uv /uvx /bin/

RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && apt-get clean

WORKDIR /opt/dbt-runtime
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-cache --no-python-downloads

ENV PATH="/opt/dbt-runtime/.venv/bin:$PATH"

ENTRYPOINT ["dbt"]
