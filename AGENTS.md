# NetProbe

Python CLI: times DNS/TCP/TLS/TTFB/download per request with raw sockets and names the bottleneck phase.

- Stack: Python 3.10+, stdlib sockets, `rich` (output only), pytest, uv.
- Layout: `cli.py` to `services/` to `probes/` (one file per phase). `report/` renders and exports. Never import upward.
- `demo.py` holds `SlowServer` (injected delays), used by `--demo` and tests.
- Vocabulary: `CONTEXT.md`. Docs: `docs/overview.md`, `docs/architecture.md`, `docs/gotchas.md`, `docs/adr/`.
- Plan in progress: `docs/planning/direct-dns-and-real-latency.md`.
- No HTTP API, so no `docs/api/`. No env vars.
- Commands: `uv sync`, `uv run pytest`, `uv run netprobe --demo`.
- Every new phase or flag needs a test with an injected delay or a failing case.
- Update `docs/` when scope or flags change.
