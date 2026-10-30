## Stack
Python 3.10+, stdlib sockets and ssl for all measuring, `rich` for terminal output only, pytest, uv.

## Module map
| Path | Responsibility |
|------|----------------|
| `src/netprobe/cli.py` | argparse, picks colored or plain output, writes JSON/CSV |
| `src/netprobe/services/measure.py` | runs the phases in order for one or N requests |
| `src/netprobe/services/probe.py` | `run_probe`: measure, summarize and diagnose in one call, used by `cli` and `demo` |
| `src/netprobe/services/analyze.py` | median, min, p95, share, bottleneck |
| `src/netprobe/services/diagnose.py` | findings that cite their numbers: bottleneck hint, server time, unstable phases |
| `src/netprobe/probes/` | one file per phase: `dns.py`, `tcp.py`, `tls.py`, `http.py` |
| `src/netprobe/report/` | `table.py` (plain and rich, `emit` picks one), `export.py` (JSON, CSV), `compare.py` (two JSON reports) |
| `src/netprobe/models.py` | `Target`, `PhaseTimings`, `RunResult`, `ProbeError` |
| `src/netprobe/demo.py` | `SlowServer` with injected delays, used by `--demo` and tests |
| `tests/` | unit tests for analysis and parsing, integration tests against `SlowServer` |

Dependencies point one way: `cli` to `services` to `probes`. Probes never import services.

## Data flow
1. `cli` parses the URL into a `Target`.
2. `probe.run_probe` calls `measure_once`: `dns.resolve` then `tcp.connect` then `tls.handshake` (https only) then `http.fetch`, each timed with `perf_counter`.
3. N `RunResult`s go to `analyze.summarize`, which returns a `Summary` with the bottleneck, then `diagnose.diagnose` turns it into findings.
4. `report.table.emit` renders it (plain or colored) and `cli` optionally exports it.

## External services
None. Targets are whatever URL the user passes. No env vars.
