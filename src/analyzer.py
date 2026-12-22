"""Pure Lab 06 analyzer: solve EE01-EE09, check region, build graphs/steps."""

from src.cases import get_case, normalize_params, validate_params
from src.fet_model import device_current, transfer_curve


def _clean(value: float) -> float:
    return 0.0 if abs(value) < 1e-12 else value


def _bisect(func, lo: float, hi: float, iterations: int = 160) -> float | None:
    """Find a root on [lo, hi] when endpoint signs bracket one; else None."""
    if hi < lo:
        return None
    try:
        f_lo = func(lo)
        f_hi = func(hi)
    except ValueError:
        return None
    if abs(f_lo) <= 1e-14:
        return lo
    if abs(f_hi) <= 1e-14:
        return hi
    if f_lo * f_hi > 0:
        return None
    for _ in range(iterations):
        mid = 0.5 * (lo + hi)
        if hi - lo < 1e-12:
            break
        f_mid = func(mid)
        if abs(f_mid) <= 1e-15:
            return mid
        if f_lo * f_mid <= 0:
            hi = mid
            f_hi = f_mid
        else:
            lo = mid
            f_lo = f_mid
    return 0.5 * (lo + hi)


def _divider_vg(params: dict) -> float:
    r1 = params["r1_kohm"]
    r2 = params["r2_kohm"]
    return params["vdd_v"] * r2 / (r1 + r2)


def _solve_case(case: dict, params: dict) -> dict:
    """Return internal solution: kind, vgsq_v, idq_ma, vg_fixed_v, warnings."""
    family = case["family"]
    bias = case["bias"]
    vdd = params["vdd_v"]
    rd = params["rd_kohm"]
    vp = params.get("vp_v")
    vt = params.get("vt_v")

    if bias == "FIXED":
        vg = params["vg_v"]
        if family == "JFET" and vg > 0:
            return {
                "kind": "invalid",
                "vg_fixed_v": vg,
                "warnings": [
                    f"VGS = VG = {vg:.3f} V > 0 V: N-channel JFET gate-source junction "
                    "อยู่ใน forward bias และนอกแบบจำลอง Shockley (VP <= VGS <= 0)"
                ],
            }
        cutoff_limit = vp if family in ("JFET", "d-MOSFET") else vt
        if vg <= cutoff_limit:
            return {"kind": "cutoff", "vgsq_v": vg, "idq_ma": 0.0, "vg_fixed_v": vg}
        idq = device_current(family, params, vg)
        return {"kind": "q", "vgsq_v": vg, "idq_ma": idq, "vg_fixed_v": vg}

    if bias == "SELF":
        rs = params["rs_kohm"]

        def f_self(vgs: float) -> float:
            return device_current(family, params, vgs) + vgs / rs

        root = _bisect(f_self, vp, 0.0)
        if root is None:
            return {
                "kind": "no_root",
                "vg_fixed_v": 0.0,
                "warnings": [
                    "ไม่พบรากทางฟิสิกส์ในช่วง VP <= VGS <= 0 สำหรับสมการ Self-Bias"
                ],
            }
        idq = device_current(family, params, root)
        return {"kind": "q", "vgsq_v": root, "idq_ma": idq, "vg_fixed_v": 0.0}

    if bias == "DIVIDER":
        vg = _divider_vg(params)
        rs = params["rs_kohm"]
        if family in ("JFET", "d-MOSFET"):
            if vg <= vp:
                return {"kind": "cutoff", "vgsq_v": vg, "idq_ma": 0.0, "vg_fixed_v": vg}
            if rs == 0.0:
                if family == "JFET" and vg > 0:
                    return {
                        "kind": "invalid",
                        "vg_fixed_v": vg,
                        "warnings": [
                            f"VGS = VG = {vg:.3f} V > 0 V: อยู่นอกแบบจำลอง Shockley ของ JFET"
                        ],
                    }
                idq = device_current(family, params, vg)
                return {"kind": "q", "vgsq_v": vg, "idq_ma": idq, "vg_fixed_v": vg}

            def f_shockley(vgs: float) -> float:
                return device_current(family, params, vgs) - (vg - vgs) / rs

            upper = 0.0 if family == "JFET" else max(0.0, vg)
            root = _bisect(f_shockley, vp, upper)
            if root is None:
                return {
                    "kind": "no_root",
                    "vg_fixed_v": vg,
                    "warnings": [
                        "ไม่พบรากทางฟิสิกส์ในช่วงที่แบบจำลองใช้ได้: เส้น Bias Line "
                        "ไม่ตัด Shockley Transfer Curve ในช่วง VGS ที่อนุญาต"
                        + (" (JFET ต้องมี VGS <= 0)" if family == "JFET" else "")
                    ],
                }
            idq = device_current(family, params, root)
            return {"kind": "q", "vgsq_v": root, "idq_ma": idq, "vg_fixed_v": vg}

        # e-MOSFET voltage divider
        if vg <= vt:
            return {"kind": "cutoff", "vgsq_v": vg, "idq_ma": 0.0, "vg_fixed_v": vg}
        if rs == 0.0:
            idq = device_current(family, params, vg)
            return {"kind": "q", "vgsq_v": vg, "idq_ma": idq, "vg_fixed_v": vg}

        def f_emos_div(vgs: float) -> float:
            return device_current(family, params, vgs) - (vg - vgs) / rs

        root = _bisect(f_emos_div, vt, vg)
        if root is None:
            return {
                "kind": "no_root",
                "vg_fixed_v": vg,
                "warnings": [
                    "ไม่พบรากทางฟิสิกส์ในช่วง VT < VGS <= VG สำหรับวงจร Voltage Divider"
                ],
            }
        idq = device_current(family, params, root)
        return {"kind": "q", "vgsq_v": root, "idq_ma": idq, "vg_fixed_v": vg}

    if bias == "FEEDBACK":
        # e-MOSFET drain-to-gate feedback, source grounded: VGS = VG = VD = VDD - ID*RD
        if vdd <= vt:
            return {"kind": "cutoff", "vgsq_v": vdd, "idq_ma": 0.0, "vg_fixed_v": None}
        if rd <= 0:
            raise ValueError("RD must be > 0 kOhm for drain feedback")

        def f_feedback(vgs: float) -> float:
            return device_current(family, params, vgs) - (vdd - vgs) / rd

        root = _bisect(f_feedback, vt, vdd)
        if root is None:
            return {
                "kind": "no_root",
                "vg_fixed_v": None,
                "warnings": [
                    "ไม่พบรากทางฟิสิกส์ของวงจร Drain-to-Gate Feedback ในช่วง VT < VGS <= VDD"
                ],
            }
        idq = device_current(family, params, root)
        return {"kind": "q", "vgsq_v": root, "idq_ma": idq, "vg_fixed_v": None}

    raise ValueError(f"unsupported bias method: {bias}")


def _finalize_qpoint(
    case: dict, params: dict, solution: dict
) -> tuple[dict | None, str, list[str]]:
    family = case["family"]
    bias = case["bias"]
    vdd = params["vdd_v"]
    rd = params["rd_kohm"]
    rs = params.get("rs_kohm", 0.0)

    if solution["kind"] in ("invalid", "no_root"):
        status = "INVALID: INPUT" if solution["kind"] == "invalid" else "WARNING: NO_PHYSICAL_ROOT"
        return None, status, list(solution.get("warnings", []))

    kind = solution["kind"]
    vgsq = _clean(solution["vgsq_v"])
    idq = _clean(solution["idq_ma"])
    vs = _clean(idq * rs)
    vd = _clean(vdd - idq * rd)
    if bias == "FEEDBACK":
        vg = vd
    else:
        vg = _clean(solution["vg_fixed_v"])
    vdsq = _clean(vd - vs)

    if family in ("JFET", "d-MOSFET"):
        limit = _clean(vgsq - params["vp_v"])
        limit_name = "VGSQ - VP"
    else:
        limit = _clean(vgsq - params["vt_v"])
        limit_name = "VGSQ - VT"
    margin = _clean(vdsq - limit)

    warnings: list[str] = []
    if kind == "cutoff":
        status = "CUTOFF"
    elif vdsq + 1e-9 >= limit:
        status = "SATURATION"
    else:
        status = "WARNING: MODEL_NOT_APPLICABLE"
        warnings.append(
            f"VDSQ = {vdsq:.3f} V < {limit_name} = {limit:.3f} V: "
            "วงจรไม่อยู่ใน Saturation ตามแบบจำลอง จึงไม่ยืนยันว่าเป็น Q-point ที่ใช้งานได้"
        )

    qpoint = {
        "idq_ma": idq,
        "vgsq_v": vgsq,
        "vdsq_v": vdsq,
        "vg_v": vg,
        "vs_v": vs,
        "vd_v": vd,
        "region_limit_v": limit,
        "vds_margin_v": margin,
    }
    return qpoint, status, warnings


def _fmt(value: float, digits: int = 3) -> str:
    return f"{value:.{digits}f}"


def _build_steps(
    case: dict,
    params: dict,
    qpoint: dict | None,
    status: str,
    warnings: list[str],
    solution: dict,
) -> list[dict]:
    family = case["family"]
    bias = case["bias"]
    vdd = params["vdd_v"]
    rd = params["rd_kohm"]
    rs = params.get("rs_kohm", 0.0)
    steps: list[dict] = []

    if family in ("JFET", "d-MOSFET"):
        device_detail = (
            "Shockley: ID = IDSS(1 - VGS/VP)^2; "
            + (
                "JFET ใช้ช่วง VP <= VGS <= 0"
                if family == "JFET"
                else "d-MOSFET ใช้ได้รวม VGS > 0"
            )
            + f" (IDSS = {_fmt(params['idss_ma'])} mA, VP = {_fmt(params['vp_v'])} V)"
        )
    else:
        device_detail = (
            "ID = K (VGS - VT)^2 เมื่อ VGS > VT; ถ้า VGS <= VT เป็น Cutoff "
            f"(K = {_fmt(params['k_ma_v2'])} mA/V², VT = {_fmt(params['vt_v'])} V)"
        )
    steps.append({"label": "Device model", "detail": device_detail})

    if bias == "FIXED":
        vg = params["vg_v"]
        bias_detail = (
            f"Source grounded (RS = 0): VGS = VG = {_fmt(vg)} V "
            f"และ VD = VDD - ID·RD = {_fmt(vdd)} - ID·{_fmt(rd)} kΩ"
        )
    elif bias == "SELF":
        vg = 0.0
        bias_detail = (
            f"Gate ต่อ Ground ผ่าน RG = {_fmt(params.get('rg_kohm', 0))} kΩ "
            "(IG ≈ 0 → RG ไม่มีผลต่อ Q ในอุดมคติ DC); "
            f"VG = {_fmt(vg)} V, VGS = -ID·RS (RS = {_fmt(rs)} kΩ)"
        )
    elif bias == "DIVIDER":
        vg = _divider_vg(params)
        bias_detail = (
            f"VG = VDD·R2/(R1+R2) = {_fmt(vdd)}·{_fmt(params['r2_kohm'])}/"
            f"({_fmt(params['r1_kohm'])}+{_fmt(params['r2_kohm'])}) = {_fmt(vg)} V; "
            f"VGS = VG - ID·RS (RS = {_fmt(rs)} kΩ)"
        )
    else:  # FEEDBACK
        vg = qpoint["vg_v"] if qpoint else None
        rg_text = _fmt(params.get("rg_kohm", 0))
        bias_detail = (
            f"Gate ต่อ Drain ผ่าน RG = {rg_text} kΩ (IG ≈ 0 → RG ไม่มีผลต่อ Q ในอุดมคติ DC); "
            f"VG = VD = VDD - ID·RD = {_fmt(vdd)} - ID·{_fmt(rd)} kΩ และ VGS = VG"
        )
    steps.append({"label": "Bias relation", "detail": bias_detail})

    if qpoint is not None:
        vgsq = qpoint["vgsq_v"]
        idq = qpoint["idq_ma"]
        if status == "CUTOFF":
            limit_name = "VP" if family in ("JFET", "d-MOSFET") else "VT"
            limit_val = params["vp_v"] if family in ("JFET", "d-MOSFET") else params["vt_v"]
            steps.append(
                {
                    "label": "Cutoff condition",
                    "detail": (
                        f"VGSQ = {_fmt(vgsq)} V <= {limit_name} = {_fmt(limit_val)} V "
                        "→ IDQ = 0.000 mA (Cutoff; ไม่ใช้สมการกำลังสองคำนวณกระแส)"
                    ),
                }
            )
        elif family in ("JFET", "d-MOSFET"):
            steps.append(
                {
                    "label": "Q-point substitution",
                    "detail": (
                        f"IDQ = IDSS(1 - VGSQ/VP)^2 = {_fmt(params['idss_ma'])}(1 - "
                        f"({_fmt(vgsq)})/({_fmt(params['vp_v'])}))^2 = {_fmt(idq)} mA"
                    ),
                }
            )
        else:
            steps.append(
                {
                    "label": "Q-point substitution",
                    "detail": (
                        f"IDQ = K(VGSQ - VT)^2 = {_fmt(params['k_ma_v2'])}"
                        f"({_fmt(vgsq)} - {_fmt(params['vt_v'])})^2 = {_fmt(idq)} mA"
                    ),
                }
            )

        steps.append(
            {
                "label": "Node voltages",
                "detail": (
                    f"VG = {_fmt(qpoint['vg_v'])} V; "
                    f"VS = IDQ·RS = {_fmt(idq)}·{_fmt(rs)} = {_fmt(qpoint['vs_v'])} V; "
                    f"VD = VDD - IDQ·RD = {_fmt(vdd)} - {_fmt(idq)}·{_fmt(rd)} = {_fmt(qpoint['vd_v'])} V; "
                    f"VDSQ = VD - VS = {_fmt(qpoint['vdsq_v'])} V"
                ),
            }
        )

        limit_name = "VGSQ - VP" if family in ("JFET", "d-MOSFET") else "VGSQ - VT"
        if status == "SATURATION":
            region_detail = (
                f"VDSQ = {_fmt(qpoint['vdsq_v'])} V >= {limit_name} = "
                f"{_fmt(qpoint['region_limit_v'])} V (margin {_fmt(qpoint['vds_margin_v'])} V) "
                "→ SATURATION ภายในแบบจำลอง"
            )
        elif status == "WARNING: MODEL_NOT_APPLICABLE":
            region_detail = (
                f"VDSQ = {_fmt(qpoint['vdsq_v'])} V < {limit_name} = "
                f"{_fmt(qpoint['region_limit_v'])} V → WARNING: MODEL_NOT_APPLICABLE "
                "(ไม่ยืนยันว่าเป็น Q-point ที่ใช้งานได้)"
            )
        else:
            region_detail = (
                f"CUTOFF: VGSQ = {_fmt(vgsq)} V ไม่ทำให้อุปกรณ์นำกระแส "
                "(IDQ = 0 mA; ไม่ตรวจ Saturation)"
            )
        steps.append({"label": "Operating region", "detail": region_detail})
    else:
        reason = warnings[0] if warnings else status
        steps.append({"label": "Model status", "detail": f"{status}: {reason}"})

    return steps


def _build_transfer_graph(
    case: dict, params: dict, qpoint: dict | None
) -> dict:
    family = case["family"]
    bias = case["bias"]
    vdd = params["vdd_v"]
    rd = params["rd_kohm"]
    rs = params.get("rs_kohm", 0.0)
    vp = params.get("vp_v")
    vt = params.get("vt_v")
    q_vgs = qpoint["vgsq_v"] if qpoint is not None else None
    q_id = qpoint["idq_ma"] if qpoint is not None else None

    vg_fixed = None
    if bias == "FIXED":
        vg_fixed = params["vg_v"]
    elif bias == "SELF":
        vg_fixed = 0.0
    elif bias == "DIVIDER":
        vg_fixed = _divider_vg(params)

    if family == "JFET":
        x_lo = min(vp, q_vgs if q_vgs is not None else vp)
        if bias == "FIXED":
            x_lo = min(x_lo, vg_fixed)
        x_hi = 0.0
    elif family == "d-MOSFET":
        x_lo = min(vp, q_vgs if q_vgs is not None else vp)
        if bias in ("FIXED", "DIVIDER"):
            x_lo = min(x_lo, vg_fixed)
        upper_candidates = [0.0]
        if q_vgs is not None:
            upper_candidates.append(q_vgs)
        if bias in ("FIXED", "DIVIDER"):
            upper_candidates.append(vg_fixed)
        x_hi = max(upper_candidates)
        if x_hi > 0:
            x_hi *= 1.08
    else:  # e-MOSFET
        lower_candidates = [0.0]
        if q_vgs is not None:
            lower_candidates.append(q_vgs)
        if bias == "FIXED":
            lower_candidates.append(vg_fixed)
        x_lo = min(lower_candidates)
        upper_candidates = [vt + 1.0]
        if q_vgs is not None:
            upper_candidates.append(q_vgs)
        if bias in ("FIXED", "DIVIDER"):
            upper_candidates.append(vg_fixed)
        if bias == "FEEDBACK":
            if q_vgs is not None:
                upper_candidates.append(q_vgs * 1.5)
            else:
                upper_candidates.append(vt + 1.0)
        x_hi = max(upper_candidates)
        if x_hi > x_lo:
            x_hi = x_hi + 0.05 * (x_hi - x_lo)

    if x_hi <= x_lo:
        x_hi = x_lo + 1.0
    if family == "JFET" and x_hi > 0:
        x_hi = 0.0
    if x_hi <= x_lo:
        x_lo = x_hi - 1.0

    curve = transfer_curve(family, params, x_lo, x_hi, 141)
    curve_max = max((point[1] for point in curve), default=0.0)
    y_max = max(curve_max, q_id if q_id is not None else 0.0, 1.0) * 1.15

    def bias_id(vgs: float) -> float | None:
        if bias == "FIXED":
            return None
        if bias == "SELF":
            return -vgs / rs
        if bias == "DIVIDER":
            if rs == 0.0:
                return None
            return (vg_fixed - vgs) / rs
        if bias == "FEEDBACK":
            return (vdd - vgs) / rd
        return None

    def sample_line(max_y: float) -> list[list[float]]:
        points: list[list[float]] = []
        for i in range(241):
            vgs = x_lo + (x_hi - x_lo) * (i / 240)
            try:
                id_ma = bias_id(vgs)
            except (ValueError, ZeroDivisionError):
                continue
            if id_ma is None:
                continue
            if -1e-9 <= id_ma <= max_y + 1e-9:
                points.append([vgs, min(max(id_ma, 0.0), max_y)])
        return points

    bias_points: list[list[float]] = []
    vertical_x = None
    if bias == "FIXED":
        vertical_x = vg_fixed
    elif bias == "DIVIDER" and rs == 0.0:
        vertical_x = vg_fixed

    if vertical_x is not None:
        if x_lo - 1e-9 <= vertical_x <= x_hi + 1e-9:
            bias_points = [[vertical_x, 0.0], [vertical_x, y_max]]
    else:
        # If the whole bias line sits above the current plot, expand y once
        # so learners can still see why there is no intersection.
        probe = []
        for i in range(241):
            vgs = x_lo + (x_hi - x_lo) * (i / 240)
            try:
                id_ma = bias_id(vgs)
            except (ValueError, ZeroDivisionError):
                id_ma = None
            if id_ma is not None and id_ma >= 0:
                probe.append(id_ma)
        if probe:
            min_probe = min(probe)
            if min_probe > y_max:
                y_max = min_probe * 1.08
        bias_points = sample_line(y_max)

    bias_name = {
        "FIXED": "Fixed bias line (VGS = VG)",
        "SELF": "Self-bias line (VGS = -ID·RS)",
        "DIVIDER": "Divider bias line (VGS = VG - ID·RS)",
        "FEEDBACK": "Drain feedback line (VGS = VDD - ID·RD)",
    }[bias]
    if family == "e-MOSFET":
        curve_name = "Square-law transfer curve"
    else:
        curve_name = "Shockley transfer curve"

    series = [
        {
            "name": curve_name,
            "color": "#0c7c83",
            "points": [[x, y] for x, y in curve],
        },
        {"name": bias_name, "color": "#c0742f", "points": bias_points},
    ]
    return {
        "title": "Transfer Characteristic × Bias Line",
        "x_label": "VGS (V)",
        "y_label": "ID (mA)",
        "series": series,
        "qpoint": [q_vgs, q_id] if qpoint is not None else None,
        "x_domain": [x_lo, x_hi],
        "y_max": y_max,
    }


def _build_load_graph(case: dict, params: dict, qpoint: dict | None) -> dict:
    vdd = params["vdd_v"]
    rd = params["rd_kohm"]
    rs = params.get("rs_kohm", 0.0)
    q_vds = qpoint["vdsq_v"] if qpoint is not None else None
    q_id = qpoint["idq_ma"] if qpoint is not None else None
    r_total = rd + rs

    if r_total > 0:
        x_lo = min(0.0, q_vds) if q_vds is not None else 0.0
        x_hi = max(vdd, q_vds) if q_vds is not None else vdd
        y_at_lo = (vdd - x_lo) / r_total
        y_at_hi = (vdd - x_hi) / r_total
        y_max = max(y_at_lo, y_at_hi, q_id if q_id is not None else 0.0, 1.0) * 1.15
        points = [[x_lo, y_at_lo], [x_hi, y_at_hi]]
        line_name = f"DC load line: VDS = {vdd:.3g} - ID·{r_total:.3g} kΩ"
    else:
        x_lo = min(0.0, q_vds) if q_vds is not None else 0.0
        x_hi = max(vdd, q_vds) if q_vds is not None else vdd
        y_max = max(q_id if q_id is not None else 0.0, 1.0) * 1.15
        points = [[vdd, 0.0], [vdd, y_max]]
        line_name = f"DC load line: VDS = VDD = {vdd:.3g} V (RD = RS = 0)"

    return {
        "title": "DC Drain Load Line",
        "x_label": "VDS (V)",
        "y_label": "ID (mA)",
        "series": [
            {
                "name": line_name,
                "color": "#4a6c9f",
                "points": [[float(x), float(y)] for x, y in points],
            }
        ],
        "qpoint": [q_vds, q_id] if qpoint is not None else None,
        "x_domain": [x_lo, x_hi],
        "y_max": y_max,
    }


def analyze_case(case_code: str, raw_params: dict | None = None) -> dict:
    """Normalize inputs, solve the selected case, and return a UI-ready result."""
    case = get_case(case_code)
    params = normalize_params(case_code, raw_params)
    validate_params(case_code, params)
    solution = _solve_case(case, params)
    qpoint, status, warnings = _finalize_qpoint(case, params, solution)
    valid_qpoint = status in ("SATURATION", "CUTOFF")
    steps = _build_steps(case, params, qpoint, status, warnings, solution)
    graphs = {
        "transfer": _build_transfer_graph(case, params, qpoint),
        "load": _build_load_graph(case, params, qpoint),
    }
    return {
        "case": {
            "code": case["code"],
            "family": case["family"],
            "bias": case["bias"],
            "bias_label": case["bias_label"],
            "title": case["title"],
        },
        "params": params,
        "status": status,
        "valid_qpoint": valid_qpoint,
        "warnings": warnings,
        "qpoint": qpoint,
        "steps": steps,
        "graphs": graphs,
        "schematic": {"family": case["family"], "bias": case["bias"]},
    }
