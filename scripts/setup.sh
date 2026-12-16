#!/usr/bin/env bash
set -euo pipefail
for tool in node corepack uv; do
  command -v "$tool" >/dev/null || {
    echo "Missing $tool. Install Node $(cat .node-version), Corepack and uv. See README.md." >&2
    exit 1
  }
done
node -e 'const [major, minor]=process.versions.node.split(".").map(Number); if (major<22 || major===22 && minor<12) process.exit(1)' || {
  echo "Use Node $(cat .node-version) or Node 22.12+." >&2
  exit 1
}
# Use the project pin without replacing a user's global package manager shims.
corepack pnpm install --frozen-lockfile
uv sync --frozen --group replay
if [[ "${1:-}" == "--hooks" ]] && git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  chmod +x .githooks/commit-msg
  git config --local core.hooksPath .githooks
fi
