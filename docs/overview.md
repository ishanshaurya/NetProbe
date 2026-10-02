# NetProbe
**What:** CLI that times each network phase of an HTTP(S) request and names the slowest. **For:** developers and students debugging "why is this slow". **Why:** one total latency number hides whether DNS, the connection, TLS, the server, or the transfer is the cost.

## In scope
- Per-phase timing: DNS, TCP connect, TLS handshake, TTFB, download
- N runs with min, median, p95. Bottleneck = largest median
- HTTP and HTTPS targets, custom CA via `--cafile`
- Colored terminal output (rich), plain output for pipes and CI
- JSON report (settings, environment, raw runs) and CSV export
- Verification through `--demo` and tests with injected delays

## Out of scope
- ICMP ping and traceroute, HTTP/2 and HTTP/3, proxies, redirects, load testing, web UI

## Status
v0.1.0 works end to end. Next: direct DNS lookup (`--resolver`) and real-latency proof, see `planning/direct-dns-and-real-latency.md`.
