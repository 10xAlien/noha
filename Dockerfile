FROM node:24.20.0-bookworm-slim AS node
FROM node AS web
WORKDIR /noha
ENV NEXT_TELEMETRY_DISABLED=1
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY apps/web/package.json apps/web/
COPY packages/protocol/package.json packages/protocol/
COPY packages/sdk/package.json packages/sdk/
RUN --mount=type=cache,target=/pnpm corepack pnpm install --store-dir /pnpm --frozen-lockfile
COPY packages packages
COPY docs docs
COPY deployments deployments
COPY ml/metrics ml/metrics
COPY apps/web apps/web
COPY tsconfig.json ./
ARG NOHA_ENGINE_PORT=8787
RUN NEXT_PUBLIC_NOHA_ENGINE_PORT=$NOHA_ENGINE_PORT corepack pnpm --filter web build && rm -rf apps/web/.next/cache

FROM ghcr.io/astral-sh/uv:0.13.9 AS uv
FROM python:3.12.13-slim-bookworm
WORKDIR /noha
ENV NEXT_TELEMETRY_DISABLED=1 PYTHONPATH=/noha/services/neuro:/noha \
    PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1 \
    UV_PYTHON_DOWNLOADS=never STELLAR_NO_UPDATE_CHECK=1
COPY --from=uv /uv /usr/local/bin/uv
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY pyproject.toml uv.lock .python-version ./
RUN --mount=type=cache,target=/root/.cache/uv UV_HTTP_TIMEOUT=180 UV_CONCURRENT_DOWNLOADS=4 uv sync --frozen --no-dev --group replay
COPY scripts/proof_build.py scripts/install_cli.py scripts/
RUN python scripts/install_cli.py
RUN sed -i 's|http://deb.debian.org|https://deb.debian.org|g' /etc/apt/sources.list.d/debian.sources \
    && apt-get -o Acquire::Retries=3 update \
    && apt-get install -y --no-install-recommends libdbus-1-3=1.14.10-1~deb12u2 libstdc++6=12.2.0-14+deb12u1 libgomp1=12.2.0-14+deb12u1 \
    && rm -rf /var/lib/apt/lists/* \
    && stellar --version && node --version
COPY --from=web /noha/ ./
COPY . .
RUN mkdir -p .noha data/cache .cache && chmod 700 .noha
CMD [".venv/bin/python", "scripts/container_demo.py"]
