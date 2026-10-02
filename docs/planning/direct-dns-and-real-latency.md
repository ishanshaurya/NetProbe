# Plan: direct DNS lookup + real-latency proof

Spec first, then agent-sized tasks. Vocabulary in `CONTEXT.md`. Decision: `docs/adr/0001-hand-rolled-dns-client.md`.

## Goal
Make the dns and tcp phases provably real, and give users a practical feature: time DNS against a chosen resolver.

## Decisions (from grilling)
| # | Decision |
|---|----------|
| 1 | `--resolver` is a user feature **and** the basis of a real DNS test |
| 2 | Hand-rolled stdlib UDP DNS client (ADR-0001) |
| 3 | Query A; query AAAA only when A has no answer (time = both queries, flagged in report) |
| 4 | TCP proof = opt-in shaped-delay test (`netem` marker) + manual `scripts/crosscheck.py` (tcp median vs system `ping`) |
| 5 | Order: baseline to `main` and push first, then `feat/direct-dns` branch and PR |
| 6 | Delete both monkeypatch tests (simulated delay is not proof) |
| 7 | Shaping helper supports macOS (dnctl+pfctl) first, then Linux (tc netem) |
| 8 | Single `--resolver HOST[:PORT]`; no compare mode (roadmap) |

Known cost of #6: default `pytest` has no TCP-blame test; only the opt-in netem test covers it.

## Spec: behavior and acceptance criteria
- `--resolver 1.1.1.1` / `127.0.0.1:5353` / `[::1]:53`: dns phase = time for the direct lookup only.
- Report header and JSON state the mode: `dns via 1.1.1.1:53 (direct)` or `dns via system`.
- Host is an IP literal: no lookup, dns ~ 0, note shown.
- Failures (each asserts the exact `dns:` error):
  - resolver unreachable or no reply → timeout error naming the resolver
  - NXDOMAIN (rcode 3) and SERVFAIL (rcode 2) → distinct messages
  - truncated reply (TC bit) → "truncated, TCP fallback unsupported"
  - reply with wrong transaction id → ignored, then timeout
  - malformed/short packet → clean error, never a crash
  - A-less host with AAAA → AAAA used; neither → "no address records"
  - bad `--resolver` value (empty, port 0 or >65535, non-numeric port) → argparse error, exit 2
- Parser handles CNAME chains and name compression pointers.

## Tasks
| # | Task | Done when |
|---|------|-----------|
| T0 | Baseline: README, docs, AGENTS.md, commit, private GitHub repo `NetProbe`, push | repo visible, `uv run pytest` green on main |
| T1 | `probes/dns.py`: `build_query`, `parse_response`, `resolve_direct` | wire-format unit tests pass incl. every failure above |
| T2 | `demo.py`: `SlowDnsServer` (real UDP, injected delay, zone dict) | real-UDP test: 250 ms delay is blamed on dns, no monkeypatch |
| T3 | CLI `--resolver`, thread through `measure`, label in report/JSON | CLI tests: valid, invalid, IP-literal, label shown |
| T4 | Delete the two monkeypatch tests; add real DNS test | grep finds no `monkeypatch.setattr` on probes |
| T5 | `scripts/shape.sh up|down <ms>` + `netem` test, skipped unless `NETPROBE_NETEM=1` and sudo | on macOS: 100 ms shaped delay raises tcp median by ~1 RTT; `down` always runs (fixture teardown) |
| T6 | `scripts/crosscheck.py` | prints tcp median vs ping avg; pass if within max(5 ms, 25%); skips cleanly if ICMP blocked |
| T7 | Docs: README "what is real vs simulated", gotchas, roadmap; PR to main | PR open, docs match code |

## Agent authority (extends `docs/gotchas.md`)
- Alone: edit code/tests, run `uv run pytest`, run `netprobe` against `--demo` and public sites.
- Needs your approval each time: `scripts/shape.sh up` (changes system network config, needs sudo), pushing, creating the repo, adding dependencies, merging the PR.
- Verify: a failing-case test must fail when its guard is removed; no tests edited to pass.

## Out of scope
Compare mode, TCP fallback for DNS, DoH/DoT, EDNS, parallel A+AAAA, Windows shaping.
