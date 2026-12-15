"""N-channel JFET transfer model (Shockley equation).

Unit system: current in mA, voltage in V.  VP is negative for an N-channel
JFET (VP = VGS(off) < 0), so the valid model range is VP <= VGS <= 0.
"""


def _validate_device(idss_ma: float, vp_v: float) -> None:
    if idss_ma <= 0:
        raise ValueError(f"IDSS must be > 0 mA, got {idss_ma}")
    if vp_v >= 0:
        raise ValueError(f"VP must be < 0 V for an N-channel JFET, got {vp_v}")


def shockley_id(idss_ma: float, vp_v: float, vgs_v: float) -> float:
    """Drain current in mA for one gate-source voltage.

    Returns 0.0 when VGS <= VP (cutoff).  Rejects VGS > 0 because the
    Shockley model used in this lab only covers VP <= VGS <= 0.
    """
    _validate_device(idss_ma, vp_v)
    if vgs_v > 0:
        raise ValueError(f"VGS must be <= 0 V in this model, got {vgs_v}")
    if vgs_v <= vp_v:
        return 0.0
    return idss_ma * (1.0 - vgs_v / vp_v) ** 2


def transfer_curve(
    idss_ma: float, vp_v: float, n_points: int = 101
) -> list[tuple[float, float]]:
    """Return ``(VGS_V, ID_mA)`` samples from VP to 0 V inclusive."""
    _validate_device(idss_ma, vp_v)
    if n_points < 2:
        raise ValueError(f"n_points must be >= 2, got {n_points}")
    span_v = -vp_v
    points: list[tuple[float, float]] = []
    for i in range(n_points):
        vgs_v = vp_v + span_v * (i / (n_points - 1))
        points.append((vgs_v, shockley_id(idss_ma, vp_v, vgs_v)))
    return points
