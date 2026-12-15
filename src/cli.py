"""CLI entry point: parse inputs, validate, run the models, render the result."""

import argparse
import sys

from src.jfet_model import transfer_curve
from src.plot import render_curve
from src.report import format_results
from src.self_bias import solve_qpoint


def _build_parser() -> argparse.ArgumentParser:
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
    return parser


def parse_inputs(argv: list[str] | None = None) -> dict:
    """Map CLI arguments to a params dict with unit-labelled keys."""
    args = _build_parser().parse_args(argv)
    return {
        "idss_ma": args.idss,
        "vp_v": args.vp,
        "vdd_v": args.vdd,
        "rd_kohm": args.rd,
        "rs_kohm": args.rs,
        "n_points": args.n,
        "out_path": args.out,
    }


def validate_inputs(params: dict) -> None:
    """Reject values outside the N-channel JFET DC model. Raises ValueError."""
    if params["idss_ma"] <= 0:
        raise ValueError(f"IDSS must be > 0 mA, got {params['idss_ma']}")
    if params["vp_v"] >= 0:
        raise ValueError(
            f"VP must be < 0 V for an N-channel JFET, got {params['vp_v']}"
        )
    if params["vdd_v"] <= 0:
        raise ValueError(f"VDD must be > 0 V, got {params['vdd_v']}")
    if params["rd_kohm"] < 0:
        raise ValueError(f"RD must be >= 0 kOhm, got {params['rd_kohm']}")
    if params["rs_kohm"] <= 0:
        raise ValueError(f"RS must be > 0 kOhm for self-bias, got {params['rs_kohm']}")


def main(argv: list[str] | None = None) -> int:
    params = parse_inputs(argv)
    try:
        validate_inputs(params)
        points = transfer_curve(
            params["idss_ma"], params["vp_v"], params["n_points"]
        )
        qpoint = solve_qpoint(
            params["vdd_v"],
            params["rd_kohm"],
            params["rs_kohm"],
            params["idss_ma"],
            params["vp_v"],
        )
        path = render_curve(points, params["out_path"], qpoint=qpoint)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    print(format_results(params, qpoint))
    print(f"Transfer points: {len(points)}")
    print(f"saved: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
