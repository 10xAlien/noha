#!/usr/bin/env bash
set -euo pipefail
# Use a separate production build so tests can coexist with a running console.
if [[ -z "${NOHA_BROWSER:-}" && -d "/Applications/Google Chrome.app" ]]; then
  export NOHA_BROWSER=chrome
fi
export NOHA_INSTANCE="${NOHA_INSTANCE:-42}" NOHA_ISOLATED_BUILD=1 NOHA_PRODUCTION=1
make build
make e2e
make test-failures
if [[ -e data/cache/heroic/public_software_paper_data.zip ]]; then
  make test-muse test-muse-onboarding
else
  echo 'HEROIC replay checks need the public recording. Run make test-muse to fetch it.'
fi
if [[ -e data/cache/eegmmidb/S001R03.edf && -d data/cache/ds004148 ]]; then
  make test-replay test-onboarding
else
  echo 'For the cap recording integrations run make test-replay test-onboarding.'
fi
if [[ -f data/cache/universe/UN_117_Lab2.bin && -f data/cache/universe_wild/UN_117_Wild.bin ]]; then
  export NOHA_TEST_RELEASE=1
  make test-muse-v6 test-muse-v7 test-wallet-local
  NOHA_BROWSER="${NOHA_BROWSER:-chromium}" make test-wallet-passkey
else
  echo 'Additional Muse S and paired wallet tests need the pinned UNIVERSE recordings.'
fi
