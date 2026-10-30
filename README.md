# NetProbe

A Python CLI that measures DNS, TCP, TLS, TTFB, and download latency using raw sockets, identifies bottlenecks, and produces reproducible network performance reports.

A slow page gives you one number, and one number says nothing about the cause. NetProbe opens a fresh connection for every run, times each step by itself, and tells you which step ate the most time.

## Install

You need Python 3.10 or newer and [uv](https://docs.astral.sh/uv/). The only dependency is `rich`, used for colored output.

```bash
git clone https://github.com/ishanshaurya/NetProbe.git
cd NetProbe
uv sync
```

## Try it in 30 seconds

```bash
uv run netprobe https://example.com
uv run netprobe --demo
```

The second command starts a local server that delays each step by a known amount, probes it, and checks that NetProbe blames the right step. If you see `MATCH` at the bottom, the tool works on your machine.

## What gets measured

| Phase | What is timed | A big number usually means |
|-------|---------------|----------------------------|
| `dns` | name lookup through your OS resolver | slow resolver, nothing cached |
| `tcp` | opening the connection, about one network round trip | the server is far away |
| `tls` | the HTTPS handshake | old TLS version, no session reuse |
| `ttfb` | request sent until the first byte comes back | slow backend or database |
| `download` | first byte until the connection closes | big response, thin bandwidth |

The bottleneck is the phase with the biggest median over all runs. One freak slow run can't hijack the answer.

Real output from `uv run netprobe https://example.com -n 5`:

```
NetProbe  https://example.com/  (5 ok, 0 failed)
ip 172.66.147.243 | TLSv1.3 | HTTP 200 | 1068 bytes

phase       median ms    min ms    p95 ms   share
dns               2.7       1.8       3.1    2.1%  #.............................
tcp              10.4       9.5      11.8    8.1%  ##............................
tls              19.1      16.4      19.4   14.8%  ####..........................
ttfb             96.8      21.2     111.4   75.0%  ######################........  <-- bottleneck
download          0.1       0.0       0.2    0.1%  ..............................

total (median of runs): 127.3 ms
bottleneck: ttfb (75% of total) - slow server-side processing - profile the backend/DB, add caching
```

In a terminal you get colored bars instead: red for the bottleneck, yellow for anything over 20%, green for the rest. Piped output and CI logs get the plain version above. `--plain` forces it.

## Options

| Flag | Meaning |
|------|---------|
| `-n 10` | number of runs, default 5 |
| `--timeout 10` | seconds before a socket gives up |
| `--cafile ca.pem` | trust only this CA bundle, for private CAs and self-signed servers |
| `--json report.json` | full report: settings, OS, Python version, every raw run |
| `--csv runs.csv` | one row per run |
| `--compare before.json after.json` | compare two saved reports phase by phase and exit |
| `--plain` | no colors |
| `--demo` | probe a local server with known delays |

Plain `http://` URLs work too. They just have no `tls` phase.

## Using it on a real problem

**Your site feels slow and you don't know why.** Run it ten times and read the bottleneck line.

```bash
uv run netprobe https://yoursite.com -n 10 --json before.json
```

A fat `ttfb` points at your backend. A fat `tls` means checking TLS 1.3 and session resumption. A fat `tcp` means your users are far from your server.

**Two regions, same app.** Probe both and compare.

```bash
uv run netprobe https://eu.yoursite.com -n 10
uv run netprobe https://us.yoursite.com -n 10
```

If `tcp` differs a lot, that's distance. If `tcp` matches but `ttfb` doesn't, one region's backend is slower.

**Before and after a fix.** Save a JSON report, ship your change (cache, CDN, upgraded TLS), save a second one, then run `uv run netprobe --compare before.json after.json`. It prints each phase's median change, ignores differences under 10% or 2 ms as noise, and says whether the bottleneck moved.

**Finding out which endpoint is the slow one.** Probe the heavy API route and a static file on the same host. If only the route has a big `ttfb`, the host is fine and the code behind that route is the problem.

**Bad network at your desk.** Run it on office WiFi, then on a phone hotspot. `tcp` and `tls` move first when the link is the issue.

Tips: use `-n 10` or more, because the first run may include a cold DNS lookup that later runs skip. Probe your own sites or public ones, and keep the runs modest.

Coming next (see `docs/planning/`): `--resolver 1.1.1.1` to time DNS against a specific server, so you can compare providers, plus a cross-check of the `tcp` phase against `ping`.

## How real is the testing?

The `--demo` server and the test suite use real sockets. The TLS tests do a real handshake with a real self-signed certificate, and the server really pauses on the wire: 150 ms before the handshake, 400 ms before the response, 100 ms spread across the body. NetProbe measured 157, 405, and 120 ms.

Two tests are weaker today. The DNS and TCP tests patch the lookup and connect calls to add a pause inside the Python process, so they prove the analysis blames the right phase but not that a slow resolver gets measured correctly. Loopback also has close to zero round-trip time, so only a run against a remote host shows a real `tcp` cost. The plan to replace both with real delay (a local DNS server, OS traffic shaping, a `ping` cross-check) is in `docs/planning/direct-dns-and-real-latency.md`.

Run the suite with `uv run pytest`.

## Limits

HTTP/1.1 only. No HTTP/3, no proxies, no redirects. The DNS phase includes whatever your OS and router cache, so repeat runs look faster than a first visit. More in `docs/gotchas.md`.
