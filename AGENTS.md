# Noha

Noha uses EEG to unlock a local ML-DSA signer.<br>
A Stellar testnet smart account checks signatures, presence and spending rules.

## Repo map

- `apps/` contains the web console, mock server and agent simulator. `services/` contains the neural engine and attack controls.
- `packages/` holds the protocol, SDK and UI. `contracts/` holds Soroban contracts and release Wasm. `deployments/` holds public IDs and receipts.
- `data/` and `ml/` cover recordings and evaluation. Browser tests live in `tests/`, automation in `scripts/` and guides in `docs/`.

## Run and test

- With Docker, run `make doctor`, then `make demo` or `docker compose up`. If it can't reach Docker, `docker context show` names the daemon in use. Open [localhost](http://localhost:3000). The browser keeps one wallet per address and port. Use `NOHA_MOCK=1 make demo` for local simulation.
- For development use [Node](.node-version), Corepack, uv and rustup. Run `make setup` and `corepack pnpm exec playwright install chromium`. Use `make dev` for mock controls or [`make live`](docs/LIVE.md) for a native headset.
- Run `make check` and `make test` before each commit. Run `make build` to verify the web build.
- Use `make deploy-testnet` to deploy the checksummed Wasm and update [public IDs](deployments/testnet.json). Rebuild with `make contracts`. Use testnet funds only.
- Run `make testnet-health` to check the published contracts and extend any that testnet would archive within 30 days. A [daily workflow](.github/workflows/testnet.yml) does the same. After a testnet reset, deploy again and update the README.
- Keep the website and previews on localhost. Publishing, tunneling or deploying them requires explicit owner authorization.

## Contribute

Use shared UI tokens and `@noha/protocol`. Run `make protocol` after schema changes. Record decisions in [docs/DECISIONS.md](docs/DECISIONS.md).
Keep secrets, pairing links, backups, raw EEG, `.noha/` and `.private/` out of Git.
Use one imperative Conventional Commit line, `type(scope): summary`, up to 72 characters with no attribution or trailers.
