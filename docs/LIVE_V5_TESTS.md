# Local headset test journal · 17 December 2026

**No Stellar transactions were submitted and no XLM moved.** These tests review a simulated instruction to Ada for 1.00 local XLM per request. A verified result means the engine checked a local ML-DSA-44 signature against the expected commitment. The digests below identify disposable test requests. None are ledger hashes.

The first five scenarios in each run use a monitor test double. The last two use synthetic four-channel signals, a controlled awake decision, simulated time and a test key store. Those cases exercise encrypted enrollment, restoration, a separate unlock, blink checks and proof confirmation through the HTTP API. The tests accessed no participant signals or real Keychain entries.

## Summary

| Run | Passed | Requested | Verified | Refused | Cancelled |
| --- | ---: | ---: | ---: | ---: | ---: |
| Initial checks | 59 | 5 | 1 | 2 | 2 |
| Added restoration via HTTP | 62 | 7 | 2 | 3 | 2 |
| Final adapter and API checks | 78 | 7 | 2 | 3 | 2 |
| Total local requests | | 19 | 5 | 8 | 6 |

The first run excluded the two scored-recording checks. Pytest rotated out its temporary journals. Its five outcomes were fresh confirmation verified, changed signer refused, explicit stop cancelled, monitor refusal refused and expired tab lease cancelled. The two later runs skipped the scored Sleep-EDF and BOAS checks because their local fixture files were absent. A separate invocation selected only those two checks and generated no requests.

Each run also forced a journal write failure. The service returned HTTP 503 before forwarding that review to the monitor. Stale confirmations, duplicate confirmations and pre-enrollment denials created no additional requests. Unlock challenges and direct credential checks had no amount or recipient.

## Restoration run

Each row combines the request and terminal event from one temporary Markdown journal. Times are UTC.

| Requested | Completed | Scenario | Outcome | Local request digest |
| --- | --- | --- | --- | --- |
| 16:39:48.514 | 16:39:48.516 | Fresh confirmation | verified | `45360d5570962639bfe4398fbdb607027306b011abd875b62b22c8f284b48d8e` |
| 16:39:48.517 | 16:39:48.519 | Changed signer | refused | `2648b92447327a9aaa3f5fde9ef78161b78ceb5c55b4f3e25521d5b7877a96a2` |
| 16:39:48.519 | 16:39:48.520 | Explicit stop | cancelled | `dfeb2e4fd29b60eb71d3b9048aa7ec1397bc1fd5b4c5a2139940156bda94349e` |
| 16:39:48.525 | 16:39:48.525 | Monitor refusal | refused | `d4b669221d73107d3268d8038bf72f812a46bf5f7da821f031ded3882f46731b` |
| 16:39:48.526 | 16:39:48.527 | Tab lease expired | cancelled | `e55553113308776d7750b7992423ddd6885caaee6021b427d6d82de3210b8cbb` |
| 16:39:52.348 | 16:39:52.357 | Restored signer | verified | `15e63095938982d3302f15b41588187eec5acf0d2e16b8601282fb35d7548aa9` |
| 16:39:52.366 | 16:39:52.374 | Enrollment erased | refused | `3881d349137d245cc5296160874e2bb12dc9b0a782f22323611ec4a636606250` |

## Final run

Each row combines the request and terminal event from one temporary Markdown journal. Times are UTC.

| Requested | Completed | Scenario | Outcome | Local request digest |
| --- | --- | --- | --- | --- |
| 16:52:25.195 | 16:52:25.199 | Fresh confirmation | verified | `f7db4e0b9bcd1df82067dce505f6ba9aa07d1200652d0b30fef57944b2954f2a` |
| 16:52:25.201 | 16:52:25.202 | Changed signer | refused | `936cb57dc533076f60eeb3946058d88a04f139129e298ab846450612a8409581` |
| 16:52:25.223 | 16:52:25.224 | Explicit stop | cancelled | `3ebcde3f6b0b9e4214dac890abd2e05e8d03f5d2d01434e5bf0aa15556a2b9bb` |
| 16:52:25.230 | 16:52:25.231 | Monitor refusal | refused | `a7261f49988d4f67c717dcb593d64e36b6c0b70ab46bd35d6127935fac268b69` |
| 16:52:25.232 | 16:52:25.233 | Tab lease expired | cancelled | `af48ab4eb4d3c631a411f2e8051a20ce0391f62538a67b390468e1deac47423a` |
| 16:52:33.226 | 16:52:33.240 | Restored signer | verified | `04ae45e5fcdafde04092e3551d8fe774d24a6fd42862a7e455ef132b915a0daa` |
| 16:52:33.255 | 16:52:33.271 | Enrollment erased | refused | `0b3660d5fc27e616b0b7a1b7adca33fa38763d1daff7cfcbe42667ef5691ad4c` |

## Reproduce locally

With the pinned wheels in the repository’s uv cache, run the following from the checkout root. This uses an isolated environment. The pytest suite uses in-process fakes. The last command creates a temporary, guarded synthetic LSL outlet on loopback. The sandbox blocked the initial socket bind. Both runs with loopback access passed. Neither created a transaction.

```sh
export UV_CACHE_DIR="$PWD/.cache/uv" UV_PROJECT_ENVIRONMENT="$PWD/.cache/live-deps"
export UV_OFFLINE=1 PYTHONPATH=services/neuro:. NUMBA_NUM_THREADS=1
uv sync --offline --frozen --group live --no-build --link-mode clone
.cache/live-deps/bin/python -m pytest -p no:cacheprovider -q services/neuro/tests/{test_live,test_live_api,test_awake}.py
.cache/live-deps/bin/python services/neuro/tests/test_live.py
```

The HTTP fixtures write temporary `local.md` files under pytest’s test directories. A normal [live browser session](LIVE.md) journals its own requests separately in `.cache/live/transactions.md`.

## Integrated checks

After the two public recordings were downloaded and checked against their SHA-256 manifests, all eight slow awake tests passed, including both scored recordings. The [integrated journal](MUSE_V5_TRANSACTIONS.md) lists these additional HTTP request digests. The two scored tests validate sleep classification and simulated enrollment. Physical headset enrollment and the Mac Keychain still need a hardware session.
