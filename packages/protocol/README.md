# @noha/protocol

Import `EngineEvent` and response types as TypeScript types. The event's `type` field narrows `data`. Use the top-level `mode` for labels. See [the changelog](CHANGELOG.md) for units and simulation boundaries.

Edit [the Pydantic models](../../services/neuro/noha/protocol.py), then run `make protocol` and `make check`. Commit the regenerated schema and declarations together. Runtime validators additionally check channel lengths and consistent simulation labels.
