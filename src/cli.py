"""CLI entry point: parse inputs, run the models, render the result."""

import argparse
import sys

from src.jfet_model import transfer_curve
from src.plot import render_curve
from src.report import format_results
from src.self_bias import solve_qpoint


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="N-channel JFET transfer characteristic and self-bias PoC"
    )
    parser.add_argument("--idss", type=float, default=8.0, help="IDSS in mA")
    parser.add_argument("--vp", type=float, default=-4.0, help="VP = VGS(off) in V (< 0)")
    parser.add_argument("--vdd", type=float, default=15.0, help="supply voltage in V")
    parser.add_argument("--rd", type=float, default=2.0, help="drain resistor in kOhm")
    parser.add_argument("--rs", type=float, default=1.0, help="source resistor in kOhm")
    parser.add_argument("--n", type=int, default=101, help="number of curve points")
    parser.add_argument(
        "--out", default="outputs/transfer_curve.png", help="output PNG path"
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        points = transfer_curve(args.idss, args.vp, args.n)
        qpoint = solve_qpoint(args.vdd, args.rd, args.rs, args.idss, args.vp)
        path = render_curve(points, args.out, qpoint=qpoint)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    params = {
        "idss_ma": args.idss,
        "vp_v": args.vp,
        "vdd_v": args.vdd,
        "rd_kohm": args.rd,
        "rs_kohm": args.rs,
    }
    print(format_results(params, qpoint))
    print(f"Transfer points: {len(points)}")
    print(f"saved: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
