import argparse
import csv
import sys

from . import __version__, report, utm


def _cell(value):
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def _report(args):
    rows, currency = report.summarize(args.files, args.level)
    if not rows:
        raise ValueError("no rows with data")
    out = open(args.output, "w", encoding="utf-8-sig", newline="") if args.output else sys.stdout
    try:
        writer = csv.writer(out)
        writer.writerow(list(rows[0]) + ["currency"])
        for row in rows:
            writer.writerow([_cell(v) for v in row.values()] + [currency])
    finally:
        if args.output:
            out.close()
    return 0


def _utm_build(args):
    print(utm.build(args.url, args.source, args.medium, args.campaign, args.content, args.term))
    return 0


def _utm_check(args):
    urls = args.urls or [line.strip() for line in sys.stdin if line.strip()]
    bad = 0
    for url in urls:
        problems = utm.check(url)
        bad += bool(problems)
        print(("PROBLEM " if problems else "OK      ") + url)
        for p in problems:
            print("  - " + p)
    return 1 if bad else 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="mwk", description="Marketing Workflow Kit")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(required=True, metavar="command")

    p = sub.add_parser("report", help="summarize Meta Ads CSV exports")
    p.add_argument("files", nargs="+")
    p.add_argument("--level", choices=report.LEVELS, default="campaign")
    p.add_argument("-o", "--output", help="CSV file to write (default: screen)")
    p.set_defaults(run=_report)

    p = sub.add_parser("utm-build", help="add UTM parameters to a link")
    p.add_argument("url")
    for name in ("source", "medium", "campaign"):
        p.add_argument("--" + name, required=True)
    p.add_argument("--content")
    p.add_argument("--term")
    p.set_defaults(run=_utm_build)

    p = sub.add_parser("utm-check", help="find mistakes in tagged links")
    p.add_argument("urls", nargs="*", help="links; read from standard input if omitted")
    p.set_defaults(run=_utm_check)

    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except (ValueError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
