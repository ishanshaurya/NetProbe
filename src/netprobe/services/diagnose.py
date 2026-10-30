from netprobe.services.analyze import PhaseStats, Summary

_HINTS = {
    "dns": "slow resolver or no caching - try a faster DNS server, longer TTLs, or dns-prefetch",
    "tcp": "high network round-trip to the server - use a closer region or a CDN",
    "tls": "slow handshake - enable TLS 1.3, session resumption, OCSP stapling",
    "ttfb": "slow server-side processing - profile the backend/DB, add caching",
    "download": "large payload or low bandwidth - compress, trim the response, use a CDN",
}


def _phase(summary: Summary, name: str) -> PhaseStats | None:
    return next((p for p in summary.phases if p.phase == name), None)


def diagnose(summary: Summary) -> list[str]:
    """Findings that cite their numbers. The first one is always the bottleneck."""
    b = summary.bottleneck
    findings = [f"{b.phase}: {_HINTS[b.phase]}"]
    tcp = _phase(summary, "tcp")
    if b.phase == "ttfb" and tcp:
        server_ms = max(0.0, b.median - tcp.median)
        findings.append(
            f"server time is about {server_ms:.0f} ms (ttfb {b.median:.0f} minus one round trip {tcp.median:.0f})"
        )
    if summary.ok >= 3:
        for p in summary.phases:
            if p.p95 > 2 * p.median and p.p95 - p.median >= 10:
                findings.append(
                    f"{p.phase} is unstable: p95 {p.p95:.0f} ms vs median {p.median:.0f} ms "
                    "(cold cache or jitter - rerun with more -n)"
                )
    return findings
