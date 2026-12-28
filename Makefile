SHELL := /bin/bash
.DEFAULT_GOAL := help
export NUMBA_NUM_THREADS := 1
export PYTHONPATH := services/neuro:.
ifneq ($(wildcard .cache/live-deps/lib/python3.12/site-packages/mne_lsl),)
ifeq ($(NOHA_UNIFIED),1)
export PYTHONPATH := services/neuro:.:$(CURDIR)/.venv/lib/python3.12/site-packages:$(CURDIR)/.cache/live-deps/lib/python3.12/site-packages
endif
endif
export NEXT_TELEMETRY_DISABLED := 1
export UV_CACHE_DIR ?= $(CURDIR)/.cache/uv
PY := .venv/bin
PNPM := corepack pnpm

.PHONY: help setup deps check test demo dev mock web protocol e2e build
help:
	@echo 'make demo | doctor | demo-native | agent-sim | test-demo | setup | check | test | wallet-local | test-wallet-local | test-wallet-passkey | eval-awake-local | guarded-lifecycle | muse-v7-local | test-muse-v7 | eval-muse-v7 | demo | muse-local | muse-v5-local | muse-v6-local | eval-muse-v6 | test-muse-v6 | live-check | live | live-local | site | dev | mock | web | protocol | e2e | test-replay | test-muse | test-muse-onboarding | test-muse-stellar | test-onboarding | test-stellar-ui | build | data | auth | auth-crossday | controls | proof-tour | proof | proof-agent | proof-passkey | proof-phase | proof-paced | eval-paced | proof-control | auth-live | auth-testnet | train | eval | eval-curves | eval-visits | eval-recovery | eval-crossday | eval-longterm | eval-holdout | eval-storage | eval-consensus | eval-phase | eval-mixed | eval-margin | eval-extended | eval-weighted | eval-dortmund | eval-reserved | eval-stability | eval-imported | eval-heroic | eval-muse | eval-muse-v3-1 | eval-muse-v4 | eval-muse-v4-1 | eval-muse-v4-2 | eval-muse-v5 | eval-muse-portable | eval-muse-universe | eval-muse-independent | eval-muse-paired | eval-muse-wallet | eval-muse-controls | eval-muse-unseen | contracts | deploy-testnet | guarded-testnet | smoke-testnet | transactions | verify-console | verify-archive | verify-testnet | testnet-health | test-failures | fetch-browser-replay | verify-browser-replay'

setup:
	bash scripts/setup.sh --hooks

deps:
	bash scripts/setup.sh

protocol:
	node scripts/protocol.mjs

check:
	bash scripts/check-hook.sh
	$(PY)/ruff check services apps/mock apps/agent-sim scripts $(wildcard data ml)
	$(PY)/ruff format --check services apps/mock apps/agent-sim scripts $(wildcard data ml)
	$(PY)/pyright
	node scripts/protocol.mjs --check
	$(PNPM) lint
	$(PNPM) typecheck
	$(PY)/pytest -q -m 'not slow'

test: verify-archive
	cd contracts && cargo build --locked -p noha-guarded --example agent
	@recordings=0; if [[ -f data/cache/universe/UN_117_Lab2.bin && -f data/cache/universe_wild/UN_117_Wild.bin ]]; then recordings=1; fi; \
	NOHA_TEST_GUARDED=1 NOHA_TEST_PERSONAL=$$recordings NOHA_TEST_GUARDED_MUSE=$$recordings $(PY)/pytest -q
	bash scripts/test-browser.sh

.PHONY: agent-sim
agent-sim:
	$(PY)/python apps/agent-sim/run.py

e2e:
	$(PNPM) exec playwright test

build:
	$(PNPM) --filter web build

.PHONY: site guarded-testnet eval-curves
site:
	node scripts/site.mjs

guarded-testnet: contracts
	node packages/sdk/src/guarded.mts --submit-testnet

eval-curves:
	$(PY)/python -m ml.eval.curves

web:
	$(PNPM) --filter web $(if $(filter 1,$(NOHA_PRODUCTION)),start,dev)

mock:
	$(PY)/python -m uvicorn apps.mock.server:create_app --factory --host 127.0.0.1 --port $$($(PY)/python -c "from noha.loopback import ENGINE_PORT; print(ENGINE_PORT)")

dev: deps
	$(PY)/python scripts/demo.py mock

.PHONY: data replay live live-local headset
# A separate live environment survives offline replay dependency syncs.
ifneq ($(wildcard .cache/live-deps/bin/python),)
live-check live-local headset: PY := .cache/live-deps/bin
endif

live-local:
	NOHA_OFFLINE=1 NOHA_TESTNET=0 $(PY)/python scripts/demo.py headset

live:
	$(PNPM) install --frozen-lockfile
	uv sync --frozen --group replay --group live
	$(PY)/python scripts/demo.py headset

headset:
	$(PY)/python -m uvicorn noha.live_api:create_app --factory --no-access-log --host 127.0.0.1 --port $$($(PY)/python -c "from noha.loopback import ENGINE_PORT; print(ENGINE_PORT)")

data:
	$(PY)/python -m data.eegmmidb

replay:
	$(PY)/python -m uvicorn noha.replay:create_app --factory --host 127.0.0.1 --port $$($(PY)/python -c "from noha.loopback import ENGINE_PORT; print(ENGINE_PORT)")

.PHONY: live-check muse-v6-local eval-muse-v6 test-muse-v6
live-check:
	$(PY)/python -m scripts.live_check

.PHONY: wallet-local guarded-local-build
guarded-local-build:
	@if [[ "$$NOHA_TEST_RELEASE" != 1 ]]; then $(PY)/python scripts/guarded_build.py; fi
	cd contracts && cargo build --locked --offline -p noha-guarded --example agent

wallet-local: guarded-local-build
	NOHA_UNIFIED=1 NOHA_GUARDED_LOCAL=1 NOHA_MUSE=1 NOHA_MUSE_V7=$(if $(filter 1,$(NOHA_MUSE_V6)),0,1) NOHA_TESTNET=0 NOHA_OFFLINE=1 $(PY)/python scripts/demo.py replay

.PHONY: test-wallet-local test-wallet-passkey
test-wallet-local:
	@NOHA_INSTANCE="$${NOHA_INSTANCE:-16}" NOHA_TEST_PAIR=$$($(PY)/python -c "import secrets; print(secrets.token_hex(32))") NOHA_E2E=unified NOHA_MUSE=1 NOHA_MUSE_V7=$(if $(filter 1,$(NOHA_MUSE_V6)),0,1) NOHA_TESTNET=0 $(PNPM) exec playwright test

test-wallet-passkey:
	@NOHA_INSTANCE=0 NOHA_TEST_PAIR=$$($(PY)/python -c "import secrets; print(secrets.token_hex(32))") NOHA_E2E=passkey NOHA_MUSE_V7=1 NOHA_TESTNET=0 $(PNPM) exec playwright test --config=playwright.passkey.config.ts

.PHONY: muse-v7-local eval-muse-v7 eval-muse-v7-repeat test-muse-v7 eval-awake-local guarded-lifecycle
muse-v7-local:
	NOHA_MUSE=1 NOHA_MUSE_V7=1 NOHA_TESTNET=0 NOHA_OFFLINE=1 $(PY)/python scripts/demo.py replay

eval-muse-v7:
	$(PY)/python -m ml.eval.muse_v7

eval-muse-v7-repeat:
	$(PY)/python -m ml.eval.muse_v7_repeat

test-muse-v7:
	NOHA_INSTANCE="$${NOHA_INSTANCE:-15}" NOHA_E2E=muse NOHA_MUSE=1 NOHA_MUSE_V7=1 NOHA_TESTNET=0 $(PNPM) exec playwright test

eval-awake-local:
	$(PY)/python -m ml.eval.awake

guarded-lifecycle: guarded-local-build
	cd contracts && cargo test --offline --locked -p noha-guarded --lib test::lifecycle::guarded_wasm_lifecycle -- --ignored --exact --nocapture

muse-v6-local:
	NOHA_MUSE=1 NOHA_MUSE_V6=1 NOHA_TESTNET=0 NOHA_OFFLINE=1 $(PY)/python scripts/demo.py replay

eval-muse-v6:
	$(PY)/python -m ml.eval.muse_v6
	$(PY)/python -m ml.eval.muse_v6_guard
	$(PY)/python -m ml.eval.muse_v6_personal

test-muse-v6:
	NOHA_INSTANCE="$${NOHA_INSTANCE:-11}" NOHA_E2E=muse NOHA_MUSE=1 NOHA_MUSE_V6=1 NOHA_TESTNET=0 $(PNPM) exec playwright test

.PHONY: muse-local muse-v5-local
muse-v5-local:
	NOHA_MUSE=1 NOHA_MUSE_V5=1 NOHA_TESTNET=0 NOHA_OFFLINE=1 $(PY)/python scripts/demo.py replay

muse-local:
	NOHA_MUSE=1 NOHA_MUSE_V4=1 NOHA_TESTNET=0 NOHA_OFFLINE=1 $(PY)/python scripts/demo.py replay

.PHONY: doctor demo-native test-demo
doctor:
	@bash scripts/doctor.sh

demo:
	@bash scripts/compose.sh up --build

test-demo:
	$(PNPM) exec playwright test --config=playwright.demo.config.ts

demo-native: deps
	@if [ "$$NOHA_MUSE" != 1 ] && [ -z "$$NOHA_RECORDINGS" ]; then $(MAKE) auth-data; fi
	NOHA_TRIAL=1 $(PY)/python scripts/demo.py replay

.PHONY: train eval eval-visits
train:
	$(PY)/python -m ml.train.metric

eval:
	$(PY)/python -m ml.eval.baseline
	$(PY)/python -m ml.eval.metric

eval-visits:
	$(PY)/python -m ml.eval.visits
	$(PY)/python -m ml.eval.permanence

.PHONY: check-sdk
check test: check-sdk
check-sdk:
	$(PNPM) test

.PHONY: check-rust test-rust contracts
check: check-rust
test: test-rust
check-rust: test-rust
	cd contracts && cargo fmt --all -- --check
	cd contracts && cargo clippy --workspace --all-targets --locked -- -D warnings

test-rust:
	cd contracts && cargo test --workspace --locked -- --include-ignored

contracts:
	$(PY)/python scripts/proof_build.py
	cd contracts && cargo test --locked -p noha-account -p noha-guarded -- --ignored

.PHONY: deploy-testnet
deploy-testnet:
	node scripts/deploy-testnet.mjs

.PHONY: test-replay test-muse test-onboarding test-stellar-ui test-muse-onboarding test-muse-stellar
test-muse-onboarding:
	NOHA_INSTANCE="$${NOHA_INSTANCE:-6}" NOHA_MUSE=1 NOHA_TESTNET=1 NOHA_E2E=onboarding $(PNPM) exec playwright test

test-muse-stellar:
	NOHA_INSTANCE="$${NOHA_INSTANCE:-6}" NOHA_MUSE=1 NOHA_TESTNET=1 NOHA_E2E=stellar $(PNPM) exec playwright test

test-muse:
	NOHA_INSTANCE="$${NOHA_INSTANCE:-6}" NOHA_E2E=muse NOHA_MUSE=1 NOHA_TESTNET=0 $(PNPM) exec playwright test

test-onboarding:
	NOHA_E2E=onboarding $(PNPM) exec playwright test

test-stellar-ui:
	NOHA_E2E=stellar $(PNPM) exec playwright test

test-replay:
	NOHA_E2E=replay $(PNPM) exec playwright test

.PHONY: smoke-testnet verify-testnet verify-archive
smoke-testnet:
	node packages/sdk/src/smoke.mts --expiry

.PHONY: verify-console
verify-console:
	node packages/sdk/src/verify.mts --receipt "$${FILE:-deployments/console.json}"

verify-archive: verify-console
	node packages/sdk/src/verify.mts --receipt deployments/demo-payment.json
	node packages/sdk/src/verify.mts --receipt deployments/muse-console.json
	node packages/sdk/src/verify.mts --receipt deployments/muse-v4-console.json
	node packages/sdk/src/guarded.mts --verify deployments/guarded.json
	node packages/sdk/src/verify.mts --offline
	$(PY)/python scripts/transactions.py --check

verify-testnet:
	node packages/sdk/src/verify.mts --receipt-rpc deployments/muse-console.json
	node packages/sdk/src/verify.mts --receipt-rpc deployments/muse-v4-console.json
	node packages/sdk/src/guarded.mts --verify-rpc deployments/guarded.json
	node packages/sdk/src/verify.mts --receipt-rpc deployments/console.json
	node packages/sdk/src/verify.mts
	$(PY)/python scripts/transactions.py --verify

.PHONY: transactions
transactions:
	$(PY)/python scripts/transactions.py

.PHONY: auth-data auth auth-live auth-testnet eval-recovery
auth-data:
	$(PY)/python -m data.eegmmidb --subjects 1 --runs 1 2 3
	$(PY)/python -m data.eegmmidb --subjects 2 --runs 2

auth: auth-data
	$(PY)/python -m noha.trial

auth-live:
	uv run --frozen --group replay --group live python -m noha.trial --live

auth-testnet: auth-data
	node packages/sdk/src/smoke.mts --eeg

eval-recovery:
	$(PY)/python -m ml.eval.recovery
	$(PY)/python -m ml.eval.visit_recovery

.PHONY: auth-crossday eval-crossday
auth-crossday eval-crossday: export OPENBLAS_NUM_THREADS := 1
auth-crossday eval-crossday: export VECLIB_MAXIMUM_THREADS := 1
auth-crossday:
	$(PY)/python -m ml.eval.sealed

eval-crossday:
	$(PY)/python -m ml.eval.crossday --compare
	$(PY)/python -m ml.eval.sealed --compare
	$(PY)/python -m ml.eval.pooled

.PHONY: controls eval-longterm eval-holdout eval-storage eval-consensus eval-mixed eval-margin eval-extended eval-weighted eval-dortmund eval-reserved eval-stability eval-imported eval-heroic eval-muse eval-muse-v3-1 eval-muse-v4 eval-muse-v4-1 eval-muse-v4-2 eval-muse-universe eval-muse-independent eval-muse-paired eval-muse-wallet eval-muse-controls eval-muse-unseen eval-phase proof-tour
controls: auth-data
	$(PY)/python -m services.attacks

eval-longterm eval-holdout eval-storage eval-consensus eval-mixed eval-margin eval-extended eval-weighted eval-dortmund eval-reserved eval-stability eval-imported eval-heroic eval-muse eval-muse-v3-1 eval-muse-v4 eval-muse-v4-1 eval-muse-v4-2 eval-muse-universe eval-muse-independent eval-muse-paired eval-muse-wallet eval-muse-controls eval-muse-unseen eval-phase proof proof-agent proof-passkey proof-phase proof-paced eval-paced proof-control: export OPENBLAS_NUM_THREADS := 1
eval-longterm eval-holdout eval-storage eval-consensus eval-mixed eval-margin eval-extended eval-weighted eval-dortmund eval-reserved eval-stability eval-imported eval-heroic eval-muse eval-muse-v3-1 eval-muse-v4 eval-muse-v4-1 eval-muse-v4-2 eval-muse-universe eval-muse-independent eval-muse-paired eval-muse-wallet eval-muse-controls eval-muse-unseen eval-phase proof proof-agent proof-passkey proof-phase proof-paced eval-paced proof-control: export VECLIB_MAXIMUM_THREADS := 1
eval-longterm:
	$(PY)/python -m ml.eval.longterm

eval-holdout:
	$(PY)/python -m ml.eval.holdout

eval-storage:
	$(PY)/python -m ml.eval.storage

eval-consensus:
	$(PY)/python -m ml.eval.consensus

eval-mixed:
	$(PY)/python -m ml.eval.coherence

eval-margin:
	$(PY)/python -m ml.eval.margin

eval-extended:
	$(PY)/python -m ml.eval.extended

eval-weighted:
	$(PY)/python -m ml.eval.extended --weighted

eval-reserved:
	$(PY)/python -m ml.eval.reserved
	$(PY)/python -m ml.eval.reserved --weighted

eval-stability:
	$(PY)/python -m ml.eval.stability

eval-imported:
	$(PY)/python -m ml.eval.imported

eval-dortmund eval-heroic:
	$(PY)/python -m ml.eval.independent $(@:eval-%=%)

eval-muse-v3-1:
	$(PY)/python -m ml.eval.muse_v3_1

eval-muse-v4:
	$(PY)/python -m ml.eval.muse_v4

eval-muse-v4-1:
	$(PY)/python -m ml.eval.muse_v4_1

eval-muse-v4-2:
	$(PY)/python -m ml.eval.muse_v4_2

.PHONY: eval-muse-v5 eval-muse-portable
eval-muse-v5:
	$(PY)/python -m ml.eval.muse_v5_transfer > ml/metrics/muse-v5-transfer.local.json
	$(PY)/python -m ml.eval.muse_v5 > ml/metrics/muse-v5.local.json
	$(PY)/python -m ml.eval.muse_v5 --stress > ml/metrics/muse-v5-stress.local.json

eval-muse-portable:
	$(PY)/python -m ml.eval.muse_quorum > ml/metrics/muse-quorum.local.json
	$(PY)/python -m ml.eval.muse_portable --heroic > ml/metrics/muse-portable.local.json

eval-muse-universe:
	$(PY)/python -m data.universe --evaluate > ml/metrics/muse-v4.2-universe.local.json
	$(PY)/python -m data.universe --evaluate --extended > ml/metrics/muse-v4.2-universe-extended.local.json
	$(PY)/python -m ml.eval.muse_transfer --interleaved > ml/metrics/muse-v4.2-universe-interleaved.local.json

eval-muse-independent:
	$(PY)/python -m ml.eval.muse_independent

eval-muse-paired:
	$(PY)/python -m ml.eval.muse --paired

eval-muse-controls:
	$(PY)/python -m ml.eval.muse_controls

eval-muse-unseen:
	$(PY)/python -m ml.eval.muse_unseen

eval-muse-wallet:
	$(PY)/python -m ml.eval.muse_wallet

eval-muse:
	$(PY)/python -m ml.eval.muse

eval-phase:
	$(PY)/python -m ml.eval.phase

proof-tour: controls proof proof-agent proof-passkey

.PHONY: proof-paced eval-paced
eval-paced:
	$(PY)/python -c 'from data.visits import prepare_return; prepare_return((1,2,3,4,5))'
	$(PY)/python -m ml.eval.paced

proof-paced: proof-build
	$(PY)/python -m scripts.paced

.PHONY: proof-build proof proof-control proof-agent proof-passkey proof-phase
proof-build:
	$(PY)/python scripts/proof_build.py
	cd contracts && cargo build --locked -p noha-account -p noha-guarded --examples

proof: proof-build
	$(PY)/python -m scripts.boundary

proof-agent: proof-build
	$(PY)/python -m scripts.boundary --agent

proof-passkey: proof-build
	$(PY)/python -m scripts.boundary --passkey

proof-phase: proof-build
	$(PY)/python -m scripts.boundary --passkey --phase

proof-control: proof-build
	$(PY)/python -m scripts.boundary --synthetic
	$(PY)/python -m scripts.boundary --synthetic --agent
	$(PY)/python -m scripts.paced --synthetic


.PHONY: verify-receipt
verify-receipt:
	$(PY)/python -m noha.receipt "$$FILE" $(if $(filter undefined,$(origin COMMITMENT)),,--commitment "$$COMMITMENT")

.PHONY: test-journey
test-journey:
	$(PNPM) exec playwright test --config=playwright.journey.config.ts

.PHONY: fetch-browser-replay verify-browser-replay
fetch-browser-replay:
	$(PY)/python -m scripts.verify_browser_replay --fetch

verify-browser-replay:
	$(PY)/python -m scripts.verify_browser_replay

.PHONY: testnet-health test-failures
testnet-health:
	node scripts/testnet-health.mjs

test-failures:
	$(PNPM) build:wallet
	$(PNPM) exec playwright test --config=playwright.failures.config.ts
