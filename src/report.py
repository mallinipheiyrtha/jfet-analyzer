"""Text report formatting (pure, no I/O)."""


def format_results(params: dict, qpoint: dict) -> str:
    """Return a unit-labelled report for the CLI."""
    lines = [
        "N-channel JFET self-bias Q-point",
        f"IDSS = {params['idss_ma']:.3f} mA    VP = {params['vp_v']:.3f} V",
        f"VDD  = {params['vdd_v']:.3f} V     RD = {params['rd_kohm']:.3f} kOhm"
        f"     RS = {params['rs_kohm']:.3f} kOhm",
        f"IDQ  = {qpoint['idq_ma']:.3f} mA",
        f"VGSQ = {qpoint['vgsq_v']:.3f} V",
        f"VDSQ = {qpoint['vdsq_v']:.3f} V",
        f"Region: {qpoint['status']}",
    ]
    for warning in qpoint["warnings"]:
        lines.append(f"WARNING: {warning}")
    return "\n".join(lines)
