import csv
import io
import json
import platform
from dataclasses import asdict
from datetime import datetime, timezone

from netprobe import __version__
from netprobe.models import RunResult
from netprobe.services.analyze import Summary

_CSV_COLUMNS = ("run", "dns_ms", "tcp_ms", "tls_ms", "ttfb_ms", "download_ms", "total_ms", "status", "bytes", "ip")


def _run_row(index: int, r: RunResult) -> dict:
    t = r.timings
    return {
        "run": index,
        "dns_ms": t.dns,
        "tcp_ms": t.tcp,
        "tls_ms": t.tls,
        "ttfb_ms": t.ttfb,
        "download_ms": t.download,
        "total_ms": t.total,
        "status": r.status,
        "bytes": r.size,
        "ip": r.ip,
    }


def to_json(summary: Summary, results: list[RunResult], runs: int, timeout: float) -> str:
    """Everything needed to reproduce and compare a measurement: environment, settings, raw runs."""
    report = {
        "meta": {
            "tool": f"netprobe {__version__}",
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "python": platform.python_version(),
            "platform": platform.platform(),
            "runs_requested": runs,
            "timeout_s": timeout,
        },
        "target": summary.target.url,
        "summary": {
            "bottleneck": summary.bottleneck.phase,
            "total_median_ms": summary.total_median,
            "phases": [asdict(p) for p in summary.phases],
        },
        "runs": [_run_row(i, r) for i, r in enumerate(results, 1)],
    }
    return json.dumps(report, indent=2)


def to_csv(results: list[RunResult]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=_CSV_COLUMNS)
    writer.writeheader()
    writer.writerows(_run_row(i, r) for i, r in enumerate(results, 1))
    return buffer.getvalue()
