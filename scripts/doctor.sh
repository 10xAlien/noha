#!/usr/bin/env bash
# Keep checks independent so one failed prerequisite never hides another.
failed=0
check() {
  if "${@:3}" >/dev/null 2>&1; then
    printf 'OK    %s\n' "$1"
  else
    printf 'FIX   %s — %s\n' "$1" "$2"
    failed=1
  fi
}
check "Docker" "Start Docker Desktop or your local Docker daemon." docker info
check "Compose" "Install the Docker Compose plugin." bash scripts/compose.sh version
port() {
  local variable="$1" value="$2"
  if [[ -f .env && -z "${!variable:-}" ]]; then
    local file_value
    file_value="$(sed -n "s/^${variable}=\\([0-9]*\\)$/\\1/p" .env | tail -1)"
    value="${file_value:-$value}"
  fi
  if [[ ! "$value" =~ ^[1-9][0-9]{0,4}$ ]] || (( value > 65535 )) ||
     (echo >/dev/tcp/127.0.0.1/"$value") >/dev/null 2>&1 || [[ "$value" = "${previous:-}" ]]; then
    printf 'FIX   Port %s — Set %s to another free TCP port in .env.\n' "$value" "$variable"
    failed=1
  else
    printf 'OK    Port %s\n' "$value"
  fi
  previous="$value"
}
port NOHA_PORT "${NOHA_PORT:-3000}"
port NOHA_ENGINE_PORT "${NOHA_ENGINE_PORT:-8787}"
rpc() {
  curl -fsS --max-time 10 https://soroban-testnet.stellar.org -H 'Content-Type: application/json' \
    -d '{"jsonrpc":"2.0","id":1,"method":"getHealth"}' | grep -q '"healthy"'
}
friendbot() {
  # No address is supplied. A healthy service rejects this request without funding.
  [[ "$(curl -sSL --max-time 10 -o /dev/null -w '%{http_code}' https://friendbot.stellar.org/)" == 400 ]]
}
check "Stellar testnet RPC" "Check DNS and HTTPS to soroban-testnet.stellar.org or use NOHA_MOCK=1." rpc
check "Friendbot" "Check DNS and HTTPS to friendbot.stellar.org or use NOHA_MOCK=1." friendbot
exit "$failed"
