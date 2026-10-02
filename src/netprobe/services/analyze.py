import math
import statistics
from dataclasses import dataclass

from netprobe.models import PHASES, RunResult, Target


@dataclass(frozen=True)
class PhaseStats:
    phase: str
    min: float
    median: float
    p95: float
    share: float  # percent of the summed phase medians


@dataclass(frozen=True)
class Summary:
    target: Target
    ok: int
    failed: int
    phases: tuple[PhaseStats, ...]
    bottleneck: PhaseStats
    total_median: float
    ip: str
    status: int
    size: int
    tls_version: str | None


def _p95(values: list[float]) -> float:
    ordered = sorted(values)
    return ordered[math.ceil(0.95 * len(ordered)) - 1]


def summarize(target: Target, results: list[RunResult], failed: int = 0) -> Summary:
    if not results:
        raise ValueError("no successful runs to summarize")
    series = {
        phase: [dict(r.timings.items())[phase] for r in results]
        for phase in PHASES
        if dict(results[0].timings.items()).get(phase) is not None
    }
    medians = {phase: statistics.median(values) for phase, values in series.items()}
    median_sum = sum(medians.values()) or 1.0
    phases = tuple(
        PhaseStats(phase, min(v), medians[phase], _p95(v), medians[phase] / median_sum * 100)
        for phase, v in series.items()
    )
    last = results[-1]
    return Summary(
        target=target,
        ok=len(results),
        failed=failed,
        phases=phases,
        bottleneck=max(phases, key=lambda p: p.median),
        total_median=statistics.median(r.timings.total for r in results),
        ip=last.ip,
        status=last.status,
        size=last.size,
        tls_version=last.tls_version,
    )
