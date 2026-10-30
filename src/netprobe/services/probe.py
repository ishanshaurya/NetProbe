from dataclasses import dataclass

from netprobe.models import ProbeError, RunResult, Target
from netprobe.services.analyze import Summary, summarize
from netprobe.services.diagnose import diagnose
from netprobe.services.measure import measure


@dataclass(frozen=True)
class Probe:
    """`summary` is None when every run failed."""

    results: list[RunResult]
    failures: list[ProbeError]
    summary: Summary | None
    findings: list[str]


def run_probe(target: Target, runs: int, timeout: float, cafile: str | None = None) -> Probe:
    results, failures = measure(target, runs, timeout, cafile)
    if not results:
        return Probe(results, failures, None, [])
    summary = summarize(target, results, len(failures))
    return Probe(results, failures, summary, diagnose(summary))
