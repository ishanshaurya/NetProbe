import json
from pathlib import Path

_NOISE_PCT = 10
_NOISE_MS = 2


def load_report(path: Path) -> dict:
    report = json.loads(path.read_text())
    if not isinstance(report, dict) or "phases" not in report.get("summary", {}):
        raise ValueError(f"{path}: not a netprobe JSON report")
    return report


def _verdict(before: float, after: float) -> str:
    delta = after - before
    pct = delta / before * 100 if before else 0.0
    if abs(delta) < _NOISE_MS or abs(pct) < _NOISE_PCT:
        return "same"
    return "faster" if delta < 0 else "slower"


def compare(before: dict, after: dict) -> str:
    """Per-phase median deltas. Changes under 10% or 2 ms count as noise."""
    medians = [
        {p["phase"]: p["median"] for p in report["summary"]["phases"]} for report in (before, after)
    ]
    lines = [f"NetProbe compare  {after['target']}  (before -> after)"]
    if before["target"] != after["target"]:
        lines.append(f"warning: targets differ, before was {before['target']}")
    lines += ["", f"{'phase':<10}{'before ms':>11}{'after ms':>10}{'delta':>9}  change"]
    for phase in dict.fromkeys([*medians[0], *medians[1]]):
        b, a = medians[0].get(phase), medians[1].get(phase)
        if b is None or a is None:
            lines.append(f"{phase:<10}{'-' if b is None else f'{b:.1f}':>11}{'-' if a is None else f'{a:.1f}':>10}{'':>9}  only in one report")
        else:
            lines.append(f"{phase:<10}{b:>11.1f}{a:>10.1f}{a - b:>+9.1f}  {_verdict(b, a)}")
    tb, ta = before["summary"]["total_median_ms"], after["summary"]["total_median_ms"]
    lines += ["", f"total (median of runs): {tb:.1f} -> {ta:.1f} ms, {_verdict(tb, ta)} ({ta - tb:+.1f} ms)"]
    bb, ab = before["summary"]["bottleneck"], after["summary"]["bottleneck"]
    lines.append(f"bottleneck: {bb}" if bb == ab else f"bottleneck moved: {bb} -> {ab}")
    return "\n".join(lines)
