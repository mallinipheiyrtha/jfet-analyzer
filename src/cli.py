"""CLI entry point: parse inputs, run the model, render the result."""

import argparse
import sys

from src.jfet_model import transfer_curve
from src.plot import render_curve


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="N-channel JFET transfer characteristic and self-bias PoC"
    )
    parser.add_argument("--idss", type=float, default=8.0, help="IDSS in mA")
    parser.add_argument("--vp", type=float, default=-4.0, help="VP = VGS(off) in V (< 0)")
    parser.add_argument("--n", type=int, default=101, help="number of curve points")
    parser.add_argument(
        "--out", default="outputs/transfer_curve.png", help="output PNG path"
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        points = transfer_curve(args.idss, args.vp, args.n)
        path = render_curve(points, args.out)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    print(f"IDSS={args.idss:g} mA, VP={args.vp:g} V, points={len(points)}")
    print(f"saved: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
