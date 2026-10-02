# Hand-rolled UDP DNS client for `--resolver`

Python's `getaddrinfo` cannot target a specific resolver, so direct lookup needs its own DNS client. We write a minimal stdlib UDP client (A query, AAAA only if no A answer) instead of adding `dnspython` or shelling out to `dig`, to keep the "raw sockets" promise, keep `rich` as the only dependency, and let tests use a local UDP DNS server speaking the same wire format. We own the edge cases (truncation, CNAME chains, name compression, timeouts) and do not implement TCP fallback.

## Considered Options

- `dnspython`: handles every edge case, but adds a dependency and library overhead inside the timed phase.
- `dig` subprocess: not portable and process spawn pollutes the timing.
