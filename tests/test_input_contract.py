from src.cli import parse_inputs, validate_inputs


p = parse_inputs([])
assert p["idss_ma"] == 8.0
assert p["vp_v"] == -4.0
assert p["vdd_v"] == 15.0
assert p["rd_kohm"] == 2.0
assert p["rs_kohm"] == 1.0
validate_inputs(p)  # valid defaults must not raise

for key, bad in [
    ("idss_ma", 0.0),
    ("vp_v", 1.0),
    ("vdd_v", 0.0),
    ("rd_kohm", -1.0),
    ("rs_kohm", 0.0),
]:
    params = dict(p)
    params[key] = bad
    try:
        validate_inputs(params)
        raise AssertionError(f"expected ValueError for {key}={bad}")
    except ValueError:
        pass

print("test_input_contract: PASS")
