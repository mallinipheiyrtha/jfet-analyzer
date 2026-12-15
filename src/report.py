"""Text report formatting (pure, no I/O)."""


def format_results(params: dict, qpoint: dict) -> str:
    """Return a unit-labelled report for the CLI."""
    lines = [
        "N-channel JFET self-bias Q-point",
        f"IDSS = {params['idss_ma']:.3f} mA    VP = {params['vp_v']:.3f} V",
        f"VDD  = {params['vdd_v']:.3f} V     RD = {params['rd_kohm']:.3f} kOhm"
        f"     RS = {params['rs_kohm']:.3f} kOhm",
        "",
        "Q-point",
        f"  IDQ  = {qpoint['idq_ma']:.3f} mA   ({qpoint['id_ratio'] * 100:.1f} % of IDSS)",
        f"  VGSQ = {qpoint['vgsq_v']:.3f} V",
        f"  VDSQ = {qpoint['vdsq_v']:.3f} V",
        f"  VG   = {qpoint['vg_v']:.3f} V",
        f"  VS   = {qpoint['vs_v']:.3f} V",
        f"  VD   = {qpoint['vd_v']:.3f} V",
        "",
        "Model check",
        f"  VGS - VP   = {qpoint['vgsq_v'] - params['vp_v']:.3f} V",
        f"  VDS margin = {qpoint['vds_margin_v']:.3f} V   (VDSQ - (VGSQ - VP))",
    ]

    if qpoint["status"] == "SATURATION":
        lines.append("  Saturation = PASS")
    elif qpoint["status"] == "CUTOFF":
        lines.append("  Saturation = N/A (cutoff)")
    else:
        lines.append("  Saturation = FAIL (model not applicable)")

    lines += [
        "",
        "Small-signal / power",
        f"  gm0 = {qpoint['gm0_ms']:.3f} mS   (2*IDSS/|VP|)",
        f"  gm  = {qpoint['gm_ms']:.3f} mS",
        f"  PD  = {qpoint['pd_mw']:.3f} mW",
        "",
        f"Region: {qpoint['status']}",
    ]
    for warning in qpoint["warnings"]:
        lines.append(f"WARNING: {warning}")
    return "\n".join(lines)
