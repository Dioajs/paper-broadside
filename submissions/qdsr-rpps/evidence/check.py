"""Read the bars of QDSR Fig. 9 in the USENIX ATC 2024 proceedings PDF."""
import argparse
import re
from decimal import Decimal
from pathlib import Path

from pypdf import PdfReader

# This edition's figure uses a pattern per series and a shared zero baseline.
RECT = re.compile(
    rb"/(H[12])\s+scn\s+([\d.]+) ([\d.]+) m\s+([\d.]+) ([\d.]+) l\s+"
    rb"([\d.]+) ([\d.]+) l\s+([\d.]+) ([\d.]+) l\s+h\s+f\b"
)
ZERO = Decimal("52.715625")


def read_bars(stream):
    series = {b"H1": [], b"H2": []}  # proxy, QDSR, respectively, from the legend
    for pattern, *coords in RECT.findall(stream):
        x, y, right, bottom, x2, top, x3, y3 = [Decimal(c.decode()) for c in coords]
        if y != ZERO:
            continue  # exclude the legend
        if (bottom, x2, x3, y3) != (y, right, x, top) or x >= right or top <= y:
            raise ValueError("Unexpected bar geometry.")
        series[pattern].append((x, right, top - y))
    if any(len(bars) != 8 for bars in series.values()):
        raise ValueError("Could not recover eight pairs. Verify the PDF edition.")
    for a, b in zip(sorted(series[b"H1"]), sorted(series[b"H2"])):
        if abs(a[1] - b[0]) > Decimal("0.00001"):
            raise ValueError("The two bars are not adjacent.")
        yield a[2], b[2]


def gain(a, b):
    return 100 * (b - a) / a


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paper", type=Path, help="USENIX atc24-wei.pdf")
    args = parser.parse_args()
    page = PdfReader(args.paper).pages[9]  # printed p. 723
    figure = page["/Resources"]["/XObject"]["/Im12"].get_object()
    for i, (proxy, qdsr) in enumerate(read_bars(figure.get_data())):
        size = "1K" if i < 4 else "32K"
        print(f"{size:3} parallelism {i%4+1}: {proxy} -> {qdsr}, {gain(proxy, qdsr):.2f}%")
    # Hypothetical runs only. Demonstrate why averaging order matters.
    runs = [(Decimal(1000), Decimal(1090)), (Decimal(5130), Decimal(5160))]
    mean_gain = sum(gain(a, b) for a, b in runs) / len(runs)
    pooled = gain(*[sum(values) for values in zip(*runs)])
    print(f"Hypothetical: mean of gains {mean_gain:.2f}%, gain of means {pooled:.2f}%")


if __name__ == "__main__":
    main()
