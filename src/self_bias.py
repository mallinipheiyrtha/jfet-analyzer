"""N-channel JFET self-bias solver and operating-region check.

Unit system: current in mA, resistance in kOhm, voltage in V.
Self-bias with a grounded gate: VG = 0, VS = ID*RS, so VGS = -ID*RS.
"""

from src.jfet_model import shockley_id


def _residual(vgs_v: float, rs_kohm: float, idss_ma: float, vp_v: float) -> float:
    """f(VGS) = ID_shockley(VGS) - (current demanded by VGS = -ID*RS)."""
    return shockley_id(idss_ma, vp_v, vgs_v) - (-vgs_v / rs_kohm)


def classify_region(vgsq_v: float, vdsq_v: float, vp_v: float) -> tuple[str, list[str]]:
    if vgsq_v <= vp_v:
        return "CUTOFF", []
    vds_limit_v = vgsq_v - vp_v
    if vdsq_v >= vds_limit_v:
        return "SATURATION", []
    warning = (
        f"VDSQ={vdsq_v:.3f} V is below VGS-VP={vds_limit_v:.3f} V: "
        "the JFET is not in saturation, so the Shockley DC model does not apply."
    )
    return "WARNING: MODEL_NOT_APPLICABLE", [warning]


def solve_qpoint(
    vdd_v: float,
    rd_kohm: float,
    rs_kohm: float,
    idss_ma: float,
    vp_v: float,
) -> dict:
    """Solve the self-bias intersection and return the Q-point.

    Returns a dict with keys ``idq_ma``, ``vgsq_v``, ``vdsq_v``, ``status``
    and ``warnings``.  Raises ValueError for inputs outside the model.
    """
    if vdd_v <= 0:
        raise ValueError(f"VDD must be > 0 V, got {vdd_v}")
    if rd_kohm < 0:
        raise ValueError(f"RD must be >= 0 kOhm, got {rd_kohm}")
    if rs_kohm <= 0:
        raise ValueError(f"RS must be > 0 kOhm for self-bias, got {rs_kohm}")
    if idss_ma <= 0:
        raise ValueError(f"IDSS must be > 0 mA, got {idss_ma}")
    if vp_v >= 0:
        raise ValueError(f"VP must be < 0 V for an N-channel JFET, got {vp_v}")

    lo_v, hi_v = vp_v, 0.0
    f_lo = _residual(lo_v, rs_kohm, idss_ma, vp_v)
    f_hi = _residual(hi_v, rs_kohm, idss_ma, vp_v)

    if f_lo == 0.0:
        vgsq_v = lo_v
    elif f_hi == 0.0:
        vgsq_v = hi_v
    elif f_lo * f_hi > 0.0:
        raise ValueError("no physical self-bias root in [VP, 0]")
    else:
        for _ in range(200):
            mid_v = 0.5 * (lo_v + hi_v)
            if hi_v - lo_v < 1e-12:
                break
            if _residual(mid_v, rs_kohm, idss_ma, vp_v) <= 0.0:
                lo_v = mid_v
            else:
                hi_v = mid_v
        vgsq_v = 0.5 * (lo_v + hi_v)

    idq_ma = shockley_id(idss_ma, vp_v, vgsq_v)
    vdsq_v = vdd_v - idq_ma * (rd_kohm + rs_kohm)
    if abs(vdsq_v) < 1e-9:  # normalise floating-point zero so reports show 0.000
        vdsq_v = 0.0
    status, warnings = classify_region(vgsq_v, vdsq_v, vp_v)

    vs_v = idq_ma * rs_kohm
    vd_v = vdd_v - idq_ma * rd_kohm
    vds_margin_v = vdsq_v - (vgsq_v - vp_v)
    id_ratio = idq_ma / idss_ma
    gm0_ms = 2.0 * idss_ma / abs(vp_v)
    gm_ms = 0.0 if vgsq_v <= vp_v else gm0_ms * (1.0 - vgsq_v / vp_v)
    pd_mw = idq_ma * vdsq_v

    return {
        "idq_ma": idq_ma,
        "vgsq_v": vgsq_v,
        "vdsq_v": vdsq_v,
        "vg_v": 0.0,
        "vs_v": vs_v,
        "vd_v": vd_v,
        "vds_margin_v": vds_margin_v,
        "id_ratio": id_ratio,
        "gm0_ms": gm0_ms,
        "gm_ms": gm_ms,
        "pd_mw": pd_mw,
        "status": status,
        "warnings": warnings,
    }
