"""Metadata, defaults, and input validation for Lab 06 cases EE01-EE09."""

import math


FIELD_META = {
    "vdd_v": {
        "label": "VDD",
        "unit": "V",
        "step": 0.5,
        "hint": "แรงดันSupply ขา Drain",
    },
    "rd_kohm": {
        "label": "RD",
        "unit": "kΩ",
        "step": 0.1,
        "hint": "ตัวต้านทาน Drain",
    },
    "rs_kohm": {
        "label": "RS",
        "unit": "kΩ",
        "step": 0.1,
        "hint": "ตัวต้านทาน Source",
    },
    "rg_kohm": {
        "label": "RG",
        "unit": "kΩ",
        "step": 100,
        "hint": "Gate resistor — ไม่มีผลต่อ Q ในอุดมคติ DC (IG ≈ 0)",
    },
    "r1_kohm": {
        "label": "R1",
        "unit": "kΩ",
        "step": 10,
        "hint": "ตัวต้านทาน Divider ด้าน VDD",
    },
    "r2_kohm": {
        "label": "R2",
        "unit": "kΩ",
        "step": 10,
        "hint": "ตัวต้านทาน Divider ด้าน GND",
    },
    "vg_v": {
        "label": "VG",
        "unit": "V",
        "step": 0.5,
        "hint": "Gate Bias Voltage (เทียบ Ground)",
    },
    "idss_ma": {
        "label": "IDSS",
        "unit": "mA",
        "step": 0.5,
        "hint": "ID ที่ VGS = 0 V",
    },
    "vp_v": {
        "label": "VP = VGS(off)",
        "unit": "V",
        "step": 0.5,
        "hint": "ต้องเป็นค่าลบสำหรับ N-channel",
    },
    "vt_v": {
        "label": "VT",
        "unit": "V",
        "step": 0.5,
        "hint": "Threshold Voltage (ต้องเปิดด้วย VGS > VT)",
    },
    "k_ma_v2": {
        "label": "K",
        "unit": "mA/V²",
        "step": 0.1,
        "hint": "Conduction parameter",
    },
}

_FIELD_ORDER = list(FIELD_META)


def _case(code, family, bias, bias_label, title, description, inputs, defaults):
    return {
        "code": code,
        "family": family,
        "bias": bias,
        "bias_label": bias_label,
        "title": title,
        "description": description,
        "inputs": list(inputs),
        "defaults": dict(defaults),
    }


CASE_DEFS = {
    "EE01": _case(
        "EE01",
        "JFET",
        "FIXED",
        "Fixed Bias",
        "JFET · Fixed Bias",
        "Gate กำหนด VGS ตรงจากแหล่งจ่าย VG และ Source ต่อ Ground",
        ("vdd_v", "rd_kohm", "vg_v", "idss_ma", "vp_v"),
        {"vdd_v": 15.0, "rd_kohm": 2.0, "rs_kohm": 0.0, "vg_v": -2.0, "idss_ma": 8.0, "vp_v": -4.0},
    ),
    "EE02": _case(
        "EE02",
        "JFET",
        "SELF",
        "Self-Bias",
        "JFET · Self-Bias",
        "Gate ต่อ Ground ผ่าน RG และ Source ใช้ RS สร้าง VGS = -ID·RS",
        ("vdd_v", "rd_kohm", "rs_kohm", "rg_kohm", "idss_ma", "vp_v"),
        {"vdd_v": 15.0, "rd_kohm": 2.0, "rs_kohm": 1.0, "rg_kohm": 1000.0, "vg_v": 0.0, "idss_ma": 8.0, "vp_v": -4.0},
    ),
    "EE03": _case(
        "EE03",
        "JFET",
        "DIVIDER",
        "Voltage-Divider Bias",
        "JFET · Voltage-Divider Bias",
        "VG มาจาก R1/R2 และ VGS = VG - ID·RS — VG ไม่เท่ากับ VGSQ",
        ("vdd_v", "rd_kohm", "rs_kohm", "r1_kohm", "r2_kohm", "idss_ma", "vp_v"),
        {"vdd_v": 15.0, "rd_kohm": 1.0, "rs_kohm": 1.0, "r1_kohm": 400.0, "r2_kohm": 100.0, "idss_ma": 8.0, "vp_v": -4.0},
    ),
    "EE04": _case(
        "EE04",
        "d-MOSFET",
        "FIXED",
        "Fixed Bias",
        "d-MOSFET · Fixed Bias",
        "d-MOSFET ทำงานได้ทั้ง VGS ลบ ศูนย์ และบวกภายใต้ Shockley",
        ("vdd_v", "rd_kohm", "vg_v", "idss_ma", "vp_v"),
        {"vdd_v": 15.0, "rd_kohm": 0.5, "rs_kohm": 0.0, "vg_v": 1.0, "idss_ma": 8.0, "vp_v": -4.0},
    ),
    "EE05": _case(
        "EE05",
        "d-MOSFET",
        "SELF",
        "Self-Bias",
        "d-MOSFET · Self-Bias",
        "Source resistor feedback กำหนดจุดทำงานของ d-MOSFET",
        ("vdd_v", "rd_kohm", "rs_kohm", "rg_kohm", "idss_ma", "vp_v"),
        {"vdd_v": 15.0, "rd_kohm": 2.0, "rs_kohm": 1.0, "rg_kohm": 1000.0, "vg_v": 0.0, "idss_ma": 8.0, "vp_v": -4.0},
    ),
    "EE06": _case(
        "EE06",
        "d-MOSFET",
        "DIVIDER",
        "Voltage-Divider Bias",
        "d-MOSFET · Voltage-Divider Bias",
        "Divider กำหนด VG และ RS กำหนด VGS = VG - ID·RS (อาจได้ VGS บวก)",
        ("vdd_v", "rd_kohm", "rs_kohm", "r1_kohm", "r2_kohm", "idss_ma", "vp_v"),
        {"vdd_v": 15.0, "rd_kohm": 0.5, "rs_kohm": 0.2, "r1_kohm": 400.0, "r2_kohm": 100.0, "idss_ma": 8.0, "vp_v": -4.0},
    ),
    "EE07": _case(
        "EE07",
        "e-MOSFET",
        "FIXED",
        "Fixed Bias",
        "e-MOSFET · Fixed Bias",
        "Gate Bias ต้องมากกว่า Threshold VT จึงจะนำกระแส",
        ("vdd_v", "rd_kohm", "vg_v", "vt_v", "k_ma_v2"),
        {"vdd_v": 15.0, "rd_kohm": 2.0, "rs_kohm": 0.0, "vg_v": 4.0, "vt_v": 2.0, "k_ma_v2": 1.0},
    ),
    "EE08": _case(
        "EE08",
        "e-MOSFET",
        "DIVIDER",
        "Voltage-Divider Bias",
        "e-MOSFET · Voltage-Divider Bias",
        "Divider ให้ VG สูงพอเปิดอุปกรณ์ และ RS ป้อนกลับเป็น VGS = VG - ID·RS",
        ("vdd_v", "rd_kohm", "rs_kohm", "r1_kohm", "r2_kohm", "vt_v", "k_ma_v2"),
        {"vdd_v": 15.0, "rd_kohm": 2.0, "rs_kohm": 0.5, "r1_kohm": 200.0, "r2_kohm": 100.0, "vt_v": 2.0, "k_ma_v2": 0.5},
    ),
    "EE09": _case(
        "EE09",
        "e-MOSFET",
        "FEEDBACK",
        "Drain-to-Gate Feedback",
        "e-MOSFET · Drain-to-Gate Feedback",
        "Gate ต่อ Drain ผ่าน RG (IG ≈ 0) จึงได้ VG = VD และ VGS = VDD - ID·RD",
        ("vdd_v", "rd_kohm", "rg_kohm", "vt_v", "k_ma_v2"),
        {"vdd_v": 12.0, "rd_kohm": 2.0, "rs_kohm": 0.0, "rg_kohm": 1000.0, "vt_v": 2.0, "k_ma_v2": 1.0},
    ),
}


def get_case(code: str) -> dict:
    key = str(code).upper()
    if key not in CASE_DEFS:
        raise ValueError(f"unknown case: {code}")
    return CASE_DEFS[key]


def normalize_params(code: str, raw: dict | None = None) -> dict:
    """Return a parameter dict with defaults applied and numbers coerced."""
    case = get_case(code)
    raw = raw or {}
    if not isinstance(raw, dict):
        raise ValueError("params must be an object")
    params = dict(case["defaults"])
    for key in case["inputs"]:
        if key in raw and raw[key] is not None and raw[key] != "":
            try:
                value = float(raw[key])
            except (TypeError, ValueError) as exc:
                raise ValueError(f"{key} must be a number") from exc
            if not math.isfinite(value):
                raise ValueError(f"{key} must be finite")
            params[key] = value
    # Ensure keys not used by the topology stay at their neutral values.
    if case["bias"] in ("FIXED", "FEEDBACK"):
        params["rs_kohm"] = 0.0
    return params


def validate_params(code: str, params: dict) -> None:
    case = get_case(code)
    family = case["family"]
    bias = case["bias"]

    if params["vdd_v"] <= 0:
        raise ValueError(f"VDD must be > 0 V, got {params['vdd_v']}")
    if params["rd_kohm"] < 0:
        raise ValueError(f"RD must be >= 0 kOhm, got {params['rd_kohm']}")
    if bias == "FEEDBACK" and params["rd_kohm"] <= 0:
        raise ValueError(
            f"RD must be > 0 kOhm for drain feedback, got {params['rd_kohm']}"
        )
    if bias == "SELF" and params["rs_kohm"] <= 0:
        raise ValueError(
            f"RS must be > 0 kOhm for self-bias, got {params['rs_kohm']}"
        )
    if bias == "DIVIDER":
        if params["rs_kohm"] < 0:
            raise ValueError(f"RS must be >= 0 kOhm, got {params['rs_kohm']}")
        if params["r1_kohm"] <= 0 or params["r2_kohm"] <= 0:
            raise ValueError("R1 and R2 must be > 0 kOhm for voltage divider")
    if "rg_kohm" in case["inputs"] and params["rg_kohm"] <= 0:
        raise ValueError(f"RG must be > 0 kOhm, got {params['rg_kohm']}")

    if family in ("JFET", "d-MOSFET"):
        if params["idss_ma"] <= 0:
            raise ValueError(f"IDSS must be > 0 mA, got {params['idss_ma']}")
        if params["vp_v"] >= 0:
            raise ValueError(f"VP must be < 0 V for N-channel {family}, got {params['vp_v']}")
    elif family == "e-MOSFET":
        if params["vt_v"] <= 0:
            raise ValueError(f"VT must be > 0 V, got {params['vt_v']}")
        if params["k_ma_v2"] <= 0:
            raise ValueError(f"K must be > 0 mA/V^2, got {params['k_ma_v2']}")
    else:
        raise ValueError(f"unsupported family: {family}")


def list_cases_public() -> list[dict]:
    """Serializable case metadata for the browser UI."""
    result = []
    for code in ("EE01", "EE02", "EE03", "EE04", "EE05", "EE06", "EE07", "EE08", "EE09"):
        case = CASE_DEFS[code]
        inputs = []
        for key in case["inputs"]:
            meta = FIELD_META[key]
            inputs.append(
                {
                    "id": key,
                    "label": meta["label"],
                    "unit": meta["unit"],
                    "step": meta["step"],
                    "hint": meta["hint"],
                }
            )
        result.append(
            {
                "code": case["code"],
                "family": case["family"],
                "bias": case["bias"],
                "bias_label": case["bias_label"],
                "title": case["title"],
                "description": case["description"],
                "inputs": inputs,
                "defaults": {key: case["defaults"][key] for key in case["inputs"]},
            }
        )
    return result
