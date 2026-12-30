"""Compare the published precision/recall/F1 columns, using local copies of both PDFs."""
import argparse
import re
import subprocess
from decimal import Decimal
from pathlib import Path

LABELS = ("Browsing", "Email", "FTP", "P2P", "Spotify", "Youtube")
METRICS = ("precision", "recall", "F1")
NUMBER = r"(\d+(?:\.\d+)?)"
ROW = re.compile(r"^\s*(" + "|".join(LABELS) + r")\s+" +
                 r"\s+".join([NUMBER] * 3) + r"(?=\s|$)", re.I)


def read_table(pdf):
    # The target table is on the left in both editions. Ignore the right column.
    text = subprocess.run(
        ["pdftotext", "-layout", "-enc", "UTF-8", str(pdf.resolve()), "-"],
        stdout=subprocess.PIPE, encoding="utf-8", check=True,
    ).stdout
    candidates = []
    for page, content in enumerate(text.split("\f"), 1):
        rows = {}
        for line in content.splitlines():
            match = ROW.match(line)
            if not match:
                continue
            label = match[1].lower()
            if label in rows:
                raise ValueError(f"Repeated row on PDF page {page}: {label}")
            rows[label] = tuple(map(Decimal, match.groups()[1:]))
        if len(rows) == len(LABELS):
            candidates.append((page, rows))
    if len(candidates) != 1:
        raise ValueError(f"Expected one complete six-row table, found {len(candidates)}")
    return candidates[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("conference", type=Path, help="IFIP Networking 2020, Table I")
    parser.add_argument("journal", type=Path, help="IEEE TCC 2023, Table 1")
    args = parser.parse_args()
    if args.conference.samefile(args.journal) or args.conference.read_bytes() == args.journal.read_bytes():
        parser.error("Use the two different publications.")
    pa, a = read_table(args.conference)
    pb, b = read_table(args.journal)
    print(f"PDF pages: IFIP {pa}, TCC {pb}. Difference = TCC - IFIP (percentage points)")
    matches = 0
    for label in LABELS:
        for metric, old, new in zip(METRICS, a[label.lower()], b[label.lower()]):
            print(f"{label:10} {metric:10} {old:6} {new:6} {new-old:+.2f}")
            matches += old == new
    print(f"Equal printed values: {matches}/{len(LABELS) * len(METRICS)}")


if __name__ == "__main__":
    main()
