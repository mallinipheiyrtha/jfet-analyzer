from src.jfet_model import shockley_id
from src.self_bias import solve_qpoint


def approx(a, b, tol=1e-6):
    return abs(a - b) <= tol


q = solve_qpoint(15, 2, 1, 8, -4)
assert approx(q["vgsq_v"], -2.0) and approx(q["idq_ma"], 2.0)
assert approx(q["vdsq_v"], 9.0)
assert q["status"] == "SATURATION" and q["warnings"] == []
assert approx(shockley_id(8, -4, q["vgsq_v"]), -q["vgsq_v"] / 1.0, 1e-9)

# Q-point details
assert approx(q["vg_v"], 0.0)
assert approx(q["vs_v"], 2.0)
assert approx(q["vd_v"], 11.0)
assert approx(q["vds_margin_v"], 7.0)
assert approx(q["id_ratio"], 0.25)
assert approx(q["gm0_ms"], 4.0)
assert approx(q["gm_ms"], 2.0)
assert approx(q["pd_mw"], 18.0)

q5 = solve_qpoint(6, 2, 1, 8, -4)
assert approx(q5["idq_ma"], 2.0) and approx(q5["vdsq_v"], 0.0)
assert q5["status"] == "WARNING: MODEL_NOT_APPLICABLE" and len(q5["warnings"]) >= 1
assert approx(q5["vds_margin_v"], -2.0)
assert approx(q5["gm_ms"], 2.0)
assert approx(q5["pd_mw"], 0.0)

for bad in [
    (15, 2, 0, 8, -4),
    (15, 2, -1, 8, -4),
    (0, 2, 1, 8, -4),
    (15, -1, 1, 8, -4),
]:
    try:
        solve_qpoint(*bad)
        raise AssertionError(f"expected ValueError for {bad}")
    except ValueError:
        pass

print("test_self_bias: PASS")
