import argparse
import sys
from pathlib import Path

from netprobe import __version__
from netprobe.demo import run_demo
from netprobe.models import parse_target
from netprobe.report.compare import compare, load_report
from netprobe.report.export import to_csv, to_json
from netprobe.report.table import render, render_rich
from netprobe.services.analyze import summarize
from netprobe.services.diagnose import diagnose
from netprobe.services.measure import measure


def _positive_int(value: str) -> int:
    n = int(value)
    if n < 1:
        raise argparse.ArgumentTypeError("must be >= 1")
    return n


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="netprobe",
        description="Time DNS, TCP, TLS, TTFB and download for a URL and find the slowest layer.",
    )
    p.add_argument("url", nargs="?", help="http:// or https:// URL (https assumed if no scheme)")
    p.add_argument("-n", "--runs", type=_positive_int, default=5, help="requests to average (default 5)")
    p.add_argument("--timeout", type=float, default=10.0, help="per-socket timeout in seconds (default 10)")
    p.add_argument("--cafile", help="trust only this CA bundle (private CAs, self-signed targets)")
    p.add_argument("--json", type=Path, metavar="PATH", help="write full JSON report")
    p.add_argument("--csv", type=Path, metavar="PATH", help="write per-run CSV")
    p.add_argument("--plain", action="store_true", help="plain text output (default when not a terminal)")
    p.add_argument("--compare", nargs=2, type=Path, metavar=("BEFORE", "AFTER"), help="compare two JSON reports and exit")
    p.add_argument("--demo", action="store_true", help="probe a local server with known injected delays")
    p.add_argument("--version", action="version", version=f"netprobe {__version__}")
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.compare:
        try:
            print(compare(*(load_report(path) for path in args.compare)))
        except (OSError, ValueError) as e:
            parser.error(str(e))
        return 0
    if args.demo:
        return run_demo(args.runs, args.timeout)
    if not args.url:
        parser.error("URL required (or use --demo)")
    try:
        target = parse_target(args.url)
    except ValueError as e:
        parser.error(str(e))

    results, failures = measure(target, args.runs, args.timeout, args.cafile)
    for failure in failures:
        print(f"run failed: {failure}", file=sys.stderr)
    if not results:
        return 1

    summary = summarize(target, results, len(failures))
    findings = diagnose(summary)
    if args.plain or not sys.stdout.isatty():
        print(render(summary, findings))
    else:
        render_rich(summary, findings)
    if args.json:
        args.json.write_text(to_json(summary, results, args.runs, args.timeout))
    if args.csv:
        args.csv.write_text(to_csv(results))
    return 0
