"""Unified DC device models for Lab 06 (N-channel JFET, d-MOSFET, e-MOSFET).

Unit system: current in mA, voltage in V, resistance in kOhm, K in mA/V^2.
All functions are pure and raise ValueError for inputs outside the model.
"""

FAMILIES = ("JFET", "d-MOSFET", "e-MOSFET")


def shockley_id(
    idss_ma: float,
    vp_v: float,
    vgs_v: float,
    allow_positive: bool = False,
) -> float:
    """Shockley drain current (mA) for JFET or depletion MOSFET.

    Returns 0.0 for cutoff (VGS <= VP).  Positive VGS is rejected by default
    (JFET); pass allow_positive=True for d-MOSFET operation above zero.
    """
    if idss_ma <= 0:
        raise ValueError(f"IDSS must be > 0 mA, got {idss_ma}")
    if vp_v >= 0:
        raise ValueError(f"VP must be < 0 V for an N-channel device, got {vp_v}")
    if not allow_positive and vgs_v > 0:
        raise ValueError(
            f"VGS must be <= 0 V for an N-channel JFET model, got {vgs_v}"
        )
    if vgs_v <= vp_v:
        return 0.0
    return idss_ma * (1.0 - vgs_v / vp_v) ** 2


def emos_id(k_ma_v2: float, vt_v: float, vgs_v: float) -> float:
    """Enhancement MOSFET square-law drain current (mA).

    Returns 0.0 for cutoff (VGS <= VT).
    """
    if k_ma_v2 <= 0:
        raise ValueError(f"K must be > 0 mA/V^2, got {k_ma_v2}")
    if vt_v <= 0:
        raise ValueError(f"VT must be > 0 V for an N-channel e-MOSFET, got {vt_v}")
    if vgs_v <= vt_v:
        return 0.0
    return k_ma_v2 * (vgs_v - vt_v) ** 2


def device_current(family: str, params: dict, vgs_v: float) -> float:
    """Drain current in mA for a family at one VGS using its own model."""
    if family == "JFET":
        return shockley_id(
            params["idss_ma"], params["vp_v"], vgs_v, allow_positive=False
        )
    if family == "d-MOSFET":
        return shockley_id(
            params["idss_ma"], params["vp_v"], vgs_v, allow_positive=True
        )
    if family == "e-MOSFET":
        return emos_id(params["k_ma_v2"], params["vt_v"], vgs_v)
    raise ValueError(f"unsupported FET family: {family}")


def transfer_curve(
    family: str,
    params: dict,
    vgs_min: float,
    vgs_max: float,
    n_points: int = 121,
) -> list[tuple[float, float]]:
    """Return ``(VGS_V, ID_mA)`` samples for plotting the device curve."""
    if n_points < 2:
        raise ValueError(f"n_points must be >= 2, got {n_points}")
    if vgs_max <= vgs_min:
        raise ValueError(f"VGS range must increase, got [{vgs_min}, {vgs_max}]")
    if family == "JFET" and vgs_max > 0:
        raise ValueError("JFET transfer curve cannot extend above VGS = 0 V")
    points: list[tuple[float, float]] = []
    for i in range(n_points):
        vgs_v = vgs_min + (vgs_max - vgs_min) * (i / (n_points - 1))
        points.append((vgs_v, device_current(family, params, vgs_v)))
    return points
