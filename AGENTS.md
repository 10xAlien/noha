# Noha

## Run locally

Use Node from [.node-version](.node-version), Corepack and uv. Run `make setup` to install dependencies and the commit hook. Use `make demo` for cross-day EEG enrollment and local signing, `make auth` for its terminal trial and `make dev` for interactive mock controls. Open the [Neural Console](http://localhost:3000) or [site](http://127.0.0.1:3000/site). All three commands run without network payments.

## Contribute

Read the [architecture](docs/ARCHITECTURE.md), [decisions](docs/DECISIONS.md) and [design handoff](docs/design/HANDOFF.md). Use the shared tokens and protocol. Run `make protocol` after schema changes and `make check` before commits. Use one imperative line in `type(scope): summary` form, at most 72 characters. Keep recordings, secrets and build output local. See the [README](README.md) for browser checks and contract builds.
