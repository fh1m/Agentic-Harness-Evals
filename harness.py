"""Standalone command line for the two offline checks in Agentic Harness."""
import argparse
import csv
import json
from pathlib import Path
import sys

from evidence import select
from robot_evidence import dispatch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    text = commands.add_parser("cite", help="Locate all search terms on the same line")
    text.add_argument("paths", nargs="+")
    text.add_argument("--term", action="append", required=True, dest="terms")
    trace = commands.add_parser("robot-evidence", help="Score an aligned Cartesian trajectory")
    trace.add_argument("csv")
    trace.add_argument("--frame", required=True)
    for key, kind in [("max-gap-ns", int), ("max-rmse-m", float), ("max-error-m", float)]:
        trace.add_argument("--" + key, type=kind, required=True)
    trace.add_argument("--min-samples", type=int, default=3)
    trace.add_argument("--min-span-ns", type=int, default=1)
    args = parser.parse_args()
    try:
        if args.command == "robot-evidence":
            return dispatch(args)
        result = select(Path.cwd(), args.paths, args.terms)
        print(json.dumps(result, indent=2))
        return 0 if result["total"] else 1
    except (OSError, ValueError, csv.Error) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
