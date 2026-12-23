"""Read one prompt per line from stdin and print JSON decisions."""

import argparse
import csv
import json
import sys
from dataclasses import asdict
from pathlib import Path

from . import TokenGuard


def evaluate(guard: TokenGuard, path: Path) -> dict[str, dict[str, int]]:
    """Count predictions by expected action without printing input text."""
    counts = {label: dict(allow=0, deny=0, review=0) for label in ("allow", "deny")}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream, strict=True)
        if rows.fieldnames != ["text", "expected"]:
            raise ValueError("CSV header must be text,expected")
        for row in rows:
            label = row["expected"]
            if None in row or label not in counts or not row["text"].strip():
                raise ValueError(f"Invalid example at CSV line {rows.line_num}")
            counts[label][guard.check(row["text"]).action] += 1
    if not any(sum(group.values()) for group in counts.values()):
        raise ValueError("CSV has no examples")
    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("policy", type=Path, help="UTF-8 JSON policy file")
    parser.add_argument("--evaluate", type=Path, metavar="CSV", help="Score a labeled text,expected CSV")
    args = parser.parse_args()
    try:
        config = json.loads(args.policy.read_text(encoding="utf-8"))
        if not isinstance(config, dict):
            raise ValueError("Expected a JSON object")
        guard = TokenGuard(**config)
    except (OSError, TypeError, ValueError) as exc:
        parser.error(f"Invalid policy: {exc}")
    if args.evaluate:
        try:
            print(json.dumps(evaluate(guard, args.evaluate), indent=2))
        except (OSError, ValueError, csv.Error) as exc:
            parser.error(f"Invalid evaluation data: {exc}")
        return 0
    for line in sys.stdin:
        decision = guard.check(line.rstrip("\r\n"))
        print(json.dumps(asdict(decision)), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
