FROM node:24.20.0-bookworm-slim AS node
FROM node AS deps
WORKDIR /noha
ENV NEXT_TELEMETRY_DISABLED=1
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY apps/web/package.json apps/web/
COPY packages/protocol/package.json packages/protocol/
COPY packages/sdk/package.json packages/sdk/
RUN --mount=type=cache,target=/pnpm corepack pnpm install --store-dir /pnpm --frozen-lockfile
COPY packages packages
COPY docs/metrics.md docs/SCORE_CURVES.md docs/TRANSACTIONS.md docs/
COPY deployments/*.json deployments/
COPY contracts/release/*.wasm contracts/release/
COPY ml/metrics/*.json ml/metrics/
COPY apps/web apps/web
COPY tsconfig.json ./
COPY scripts/site.mjs scripts/
FROM deps AS bundle
RUN NEXT_PUBLIC_NOHA_DOCKER=1 corepack pnpm build:wallet

FROM node AS demo-0
WORKDIR /noha
COPY --from=bundle /noha/dist/wallet dist/wallet
COPY scripts/serve-demo.mjs scripts/
COPY vercel.json ./
RUN mkdir -m 700 vaults && chown node:node vaults
USER node
CMD ["node", "scripts/serve-demo.mjs"]

# Explicit offline controls retain their synthetic Python event source.
FROM deps AS web
ARG NOHA_ENGINE_PORT=8787
RUN NEXT_PUBLIC_NOHA_ENGINE_PORT=$NOHA_ENGINE_PORT corepack pnpm --filter web build && rm -rf apps/web/.next/cache

FROM ghcr.io/astral-sh/uv:0.13.9 AS uv
FROM python:3.12.13-slim-bookworm AS demo-1
WORKDIR /noha
ENV NEXT_TELEMETRY_DISABLED=1 PYTHONPATH=/noha/services/neuro:/noha \
    PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1 \
    UV_PYTHON_DOWNLOADS=never STELLAR_NO_UPDATE_CHECK=1
COPY --from=uv /uv /usr/local/bin/uv
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY pyproject.toml uv.lock .python-version ./
RUN --mount=type=cache,target=/root/.cache/uv UV_HTTP_TIMEOUT=180 UV_CONCURRENT_DOWNLOADS=4 uv sync --frozen --no-dev --group replay
RUN sed -i 's|http://deb.debian.org|https://deb.debian.org|g' /etc/apt/sources.list.d/debian.sources \
    && apt-get -o Acquire::Retries=3 update \
    && apt-get install -y --no-install-recommends libstdc++6 libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=web /noha/ ./
COPY . .
CMD [".venv/bin/python", "scripts/container_demo.py"]

FROM demo-0 AS default
