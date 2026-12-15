from src.jfet_model import shockley_id, transfer_curve


def approx(a, b, tol=1e-9):
    return abs(a - b) <= tol


assert approx(shockley_id(8, -4, 0), 8.0)
assert approx(shockley_id(8, -4, -4), 0.0)  # boundary: cutoff
assert approx(shockley_id(8, -4, -2), 2.0)
assert approx(shockley_id(8, -4, -3.9), 8 * (1 - 0.975) ** 2)

for bad in [(0, -4, 0), (-1, -4, 0), (8, 0, 0), (8, 1, 0), (8, -4, 0.5)]:
    try:
        shockley_id(*bad)
        raise AssertionError(f"expected ValueError for {bad}")
    except ValueError:
        pass

pts = transfer_curve(8, -4, 101)
assert len(pts) == 101
assert approx(pts[0][0], -4.0) and approx(pts[-1][0], 0.0)
assert all(0.0 <= id_ma <= 8.0 for _, id_ma in pts)

try:
    transfer_curve(8, -4, 1)
    raise AssertionError("expected ValueError for n_points < 2")
except ValueError:
    pass

print("test_jfet_model: PASS")
