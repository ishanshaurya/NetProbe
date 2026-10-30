import sys

from netprobe.services.analyze import Summary

_BAR_WIDTH = 30
_RICH_BAR_WIDTH = 20


def render_rich(summary: Summary, findings: list[str]) -> None:
    """Colored table: bottleneck bar red, phases over 20% yellow, the rest green."""
    from rich.console import Console
    from rich.table import Table
    from rich.text import Text

    t = summary.target
    console = Console()
    console.print(f"[bold]NetProbe[/bold]  {t.url}  ({summary.ok} ok, {summary.failed} failed)")
    console.print(
        f"[dim]ip {summary.ip} | {summary.tls_version or 'no TLS'} | HTTP {summary.status} | {summary.size} bytes[/dim]"
    )
    table = Table(box=None, padding=(0, 1))
    for column, justify in (("phase", "left"), ("median", "right"), ("min", "right"),
                            ("p95", "right"), ("share", "right"), ("", "left"), ("", "left")):
        table.add_column(column, justify=justify, no_wrap=True)
    for p in summary.phases:
        color = "red" if p is summary.bottleneck else "yellow" if p.share >= 20 else "green"
        filled = round(p.share / 100 * _RICH_BAR_WIDTH)
        bar = Text("█" * filled, style=color) + Text("░" * (_RICH_BAR_WIDTH - filled), style="grey37")
        label = Text("<-- bottleneck", style="bold red") if p is summary.bottleneck else ""
        table.add_row(p.phase, f"{p.median:.1f}", f"{p.min:.1f}", f"{p.p95:.1f}", f"{p.share:.1f}%", bar, label)
    console.print(table)
    b = summary.bottleneck
    console.print(f"total (median of runs): [bold]{summary.total_median:.1f} ms[/bold]")
    console.print(f"bottleneck: [bold red]{b.phase}[/bold red] ({b.share:.0f}% of total)")
    for finding in findings:
        console.print(f"  - {finding}", markup=False)


def render(summary: Summary, findings: list[str]) -> str:
    t = summary.target
    lines = [
        f"NetProbe  {t.url}  ({summary.ok} ok, {summary.failed} failed)",
        f"ip {summary.ip} | {summary.tls_version or 'no TLS'} | HTTP {summary.status} | {summary.size} bytes",
        "",
        f"{'phase':<10}{'median ms':>11}{'min ms':>10}{'p95 ms':>10}{'share':>8}",
    ]
    for p in summary.phases:
        filled = round(p.share / 100 * _BAR_WIDTH)
        bar = "#" * filled + "." * (_BAR_WIDTH - filled)
        mark = "  <-- bottleneck" if p is summary.bottleneck else ""
        lines.append(
            f"{p.phase:<10}{p.median:>11.1f}{p.min:>10.1f}{p.p95:>10.1f}{p.share:>7.1f}%  {bar}{mark}"
        )
    b = summary.bottleneck
    lines += [
        "",
        f"total (median of runs): {summary.total_median:.1f} ms",
        f"bottleneck: {b.phase} ({b.share:.0f}% of total)",
        *(f"  - {finding}" for finding in findings),
    ]
    return "\n".join(lines)


def emit(summary: Summary, findings: list[str], plain: bool = False) -> None:
    """Colored table on a terminal, plain text when piped or forced."""
    if plain or not sys.stdout.isatty():
        print(render(summary, findings))
    else:
        render_rich(summary, findings)
