"""EMVOD Eq. (12) vs scheduler_emvod.rs lines 251–254, equal RTTs only.

Assume an existing connection, valid bandwidth estimates, two sendable paths,
group 0, zero offsets, no losses, no retransmission and no cross-path ACKs.
No packet, buffer or network allocation is performed.
"""
import argparse
from fractions import Fraction
from math import ceil, isfinite


def positive_int(value):
    n = int(value)
    if not 0 < n <= 2**53:
        raise argparse.ArgumentTypeError("Use a positive integer no larger than 2**53.")
    return n


def allocation(frame, main, backup):
    # Equal RTTs make the head start zero. Retain the exact proportional share.
    paper = Fraction(frame * main, main + backup)
    t = float(frame) / (float(main) + float(backup))
    # Keep the left-to-right order of the floating point operations at line 252.
    position = (t * float(main)) / t * float(backup)
    product = float(frame) * position
    if not isfinite(product) or product >= 2**64:
        raise ValueError("Outside the range used here to compare the u64 length.")
    return paper, t, position, ceil(product)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frame", type=positive_int, default=1000, help="bytes")
    parser.add_argument("--main", type=positive_int, default=100000, help="bytes/s")
    parser.add_argument("--backup", type=positive_int, default=100000, help="bytes/s")
    args = parser.parse_args()
    share, t, position, length = allocation(args.frame, args.main, args.backup)
    print(f"Equation (12): main {share} B, backup {args.frame - share} B")
    print(f"Equal RTT: t_share={t:.12g} s, cur_pos={position:.12g}")
    print(f"Length argument: {length} B, within frame: {0 <= length <= args.frame}")


if __name__ == "__main__":
    main()
