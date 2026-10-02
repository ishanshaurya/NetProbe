# Gotchas

- **Cold DNS:** the OS and resolver cache answers, so run 1 can be much slower than the rest. The median hides it. Compare `p95` or use more runs.
- **TTFB is a bundle:** it holds one network round trip plus server work, and behind a CDN also the edge-to-origin hop. Rough server time is `ttfb - tcp`.
- **TCP means the nearest edge:** behind a CDN or anycast address, `tcp` measures the edge, not your origin.
- **Loopback has no latency:** tests against `127.0.0.1` can't show a real `tcp` cost.
- **Simulated tests:** the DNS and TCP delay tests patch code in-process. See `planning/direct-dns-and-real-latency.md` for the replacement.
- **`--cafile` replaces defaults:** only the given CA is trusted, system roots are not loaded.
- **Redirects aren't followed:** a 301 is timed as the response you got.
- **Self-signed cert for tests:** `demo.make_self_signed` needs the `openssl` CLI. Without it the demo falls back to plain HTTP and the TLS tests skip.
- **Don't hammer sites:** probe your own or public ones, with modest `-n`.

## Agent authority
- **Alone:** edit code and tests, run `uv run pytest`, run `netprobe` against `--demo` and public sites.
- **Needs the owner's approval:** commits, pushes, creating or deleting repos, adding dependencies, anything that changes system network settings (the planned `scripts/shape.sh` needs sudo), merging PRs.
- **Review rule:** failing-case tests must fail when their guard is removed. No tests edited to pass.
