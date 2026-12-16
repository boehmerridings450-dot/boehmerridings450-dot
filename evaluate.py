"""Run a deterministic regression suite against synthetic inquiries."""
import csv
import sys
from collections import Counter
from pathlib import Path

from trade import classify


def evaluate(path: Path) -> int:
    seen, totals, misses = {}, Counter(), Counter()
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for number, row in enumerate(csv.DictReader(handle), 1):
            actual, expected = classify(row, seen), row["expected"]
            totals[expected] += 1
            if actual != expected:
                misses[expected] += 1
                print(f"样本 {number}: 预期 {expected}, 实际 {actual}")
    if not totals:
        raise ValueError("样本为空")
    for label, count in totals.items():
        print(f"{label}: {count - misses[label]}/{count}")
    print(f"合计: {totals.total()-misses.total()}/{totals.total()}")
    return int(bool(misses))


if __name__ == "__main__":
    sys.exit(evaluate(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("cases.csv")))

