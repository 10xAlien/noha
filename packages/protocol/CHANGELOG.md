# Protocol v0

## Initial platform contract

- JSON Schema and TypeScript come from Pydantic. Import `EngineEvent` from `@noha/protocol`. Every event carries top-level mode, type, data and Unix time in milliseconds. Other timestamps use the same unit except `windowSeconds`. Optional fields may be absent or null. Decimal amounts are strings.
- Restrict `eeg.frame` to synthetic mock data. No personal or public raw samples leave the engine. Replay emits derived quality and bands. T9/T10 occupy the TP9/TP10 display positions and require visible proxy labels.
- No raw similarity scores. Mock confidence is illustrative. The replay viewer makes no authentication decision. Liveness is marked simulated outside live mode.
- Mock transactions have no explorer URL, hash or cost. A null `txHash` cannot be used as a receipt. Mock accounts have null addresses. Metrics remain empty until measured.
- `POST /mock/headset-off` changes the shared local simulation. `POST /liveness/challenge` completes a scripted response. An enrollment or source reset clears pending approvals. The mock never requests credentials.
