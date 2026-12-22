"""Lab 06 tests: unified FET models, EE01-EE09 analyzer, and web API."""

import unittest


class DeviceModelTests(unittest.TestCase):
    def test_shockley_core_and_cutoff(self):
        from src.fet_model import shockley_id

        self.assertAlmostEqual(shockley_id(8, -4, 0), 8.0)
        self.assertAlmostEqual(shockley_id(8, -4, -4), 0.0)
        self.assertAlmostEqual(shockley_id(8, -4, -2), 2.0)

    def test_shockley_rejects_positive_vgs_unless_dmos(self):
        from src.fet_model import shockley_id

        with self.assertRaises(ValueError):
            shockley_id(8, -4, 0.5)
        self.assertAlmostEqual(shockley_id(8, -4, 1.0, allow_positive=True), 12.5)

    def test_emos_threshold_square_law(self):
        from src.fet_model import emos_id

        self.assertAlmostEqual(emos_id(1, 2, 2), 0.0)
        self.assertAlmostEqual(emos_id(1, 2, 1), 0.0)
        self.assertAlmostEqual(emos_id(1, 2, 4), 4.0)

    def test_device_current_selects_family(self):
        from src.fet_model import device_current

        self.assertAlmostEqual(
            device_current("JFET", {"idss_ma": 8, "vp_v": -4}, -2), 2.0
        )
        self.assertAlmostEqual(
            device_current(
                "d-MOSFET", {"idss_ma": 8, "vp_v": -4}, 1.0
            ),
            12.5,
        )
        self.assertAlmostEqual(
            device_current(
                "e-MOSFET",
                {"vt_v": 2, "k_ma_v2": 1},
                4.0,
            ),
            4.0,
        )


class CaseMetadataTests(unittest.TestCase):
    def test_nine_cases_are_defined(self):
        from src.cases import CASE_DEFS

        self.assertEqual(
            sorted(CASE_DEFS), ["EE01", "EE02", "EE03", "EE04", "EE05", "EE06", "EE07", "EE08", "EE09"]
        )
        for code, meta in CASE_DEFS.items():
            self.assertIn(meta["family"], {"JFET", "d-MOSFET", "e-MOSFET"}, code)
            self.assertIn(meta["bias"], {"FIXED", "SELF", "DIVIDER", "FEEDBACK"}, code)
            self.assertTrue(meta["inputs"], code)
            self.assertTrue(meta["defaults"], code)

    def test_validate_rejects_bad_values(self):
        from src.cases import validate_params

        bad_cases = [
            ("EE02", {"vdd_v": 0}),
            ("EE02", {"rd_kohm": -1}),
            ("EE02", {"rs_kohm": 0}),
            ("EE03", {"r1_kohm": 0}),
            ("EE03", {"r2_kohm": -2}),
            ("EE07", {"vt_v": 0}),
            ("EE07", {"k_ma_v2": 0}),
            ("EE09", {"rd_kohm": 0}),
        ]
        for code, override in bad_cases:
            from src.cases import normalize_params

            params = normalize_params(code, override)
            with self.assertRaises(ValueError, msg=f"{code} {override}"):
                validate_params(code, params)


class AnalyzerReferenceCasesTests(unittest.TestCase):
    def _q(self, code, params=None):
        from src.analyzer import analyze_case

        result = analyze_case(code, params)
        self.assertIsNotNone(result["qpoint"], msg=f"{code}: {result['warnings']}")
        return result, result["qpoint"]

    def test_ee01_jfet_fixed(self):
        result, q = self._q("EE01")
        self.assertEqual(result["status"], "SATURATION")
        self.assertTrue(result["valid_qpoint"])
        self.assertAlmostEqual(q["idq_ma"], 2.0, places=6)
        self.assertAlmostEqual(q["vgsq_v"], -2.0, places=6)
        self.assertAlmostEqual(q["vdsq_v"], 11.0, places=6)
        self.assertAlmostEqual(q["vg_v"], -2.0, places=6)
        self.assertAlmostEqual(q["vs_v"], 0.0, places=6)
        self.assertAlmostEqual(q["vd_v"], 11.0, places=6)

    def test_ee02_jfet_self_bias(self):
        result, q = self._q("EE02")
        self.assertEqual(result["status"], "SATURATION")
        self.assertAlmostEqual(q["idq_ma"], 2.0, places=6)
        self.assertAlmostEqual(q["vgsq_v"], -2.0, places=6)
        self.assertAlmostEqual(q["vdsq_v"], 9.0, places=6)
        self.assertAlmostEqual(q["vg_v"], 0.0, places=6)
        self.assertAlmostEqual(q["vs_v"], 2.0, places=6)
        self.assertAlmostEqual(q["vd_v"], 11.0, places=6)

    def test_ee03_jfet_divider_physical_root(self):
        result, q = self._q("EE03")
        self.assertEqual(result["status"], "SATURATION")
        self.assertAlmostEqual(q["vg_v"], 3.0, places=6)
        self.assertAlmostEqual(q["vgsq_v"], -1.1270166538, places=6)
        self.assertAlmostEqual(q["idq_ma"], 4.1270166538, places=6)
        self.assertAlmostEqual(q["vdsq_v"], 6.7459666924, places=6)

    def test_ee04_dmos_fixed_positive_vgs(self):
        result, q = self._q("EE04")
        self.assertEqual(result["status"], "SATURATION")
        self.assertAlmostEqual(q["vgsq_v"], 1.0, places=6)
        self.assertAlmostEqual(q["idq_ma"], 12.5, places=6)
        self.assertAlmostEqual(q["vdsq_v"], 8.75, places=6)

    def test_ee05_dmos_self_bias(self):
        result, q = self._q("EE05")
        self.assertEqual(result["status"], "SATURATION")
        self.assertAlmostEqual(q["idq_ma"], 2.0, places=6)
        self.assertAlmostEqual(q["vgsq_v"], -2.0, places=6)
        self.assertAlmostEqual(q["vdsq_v"], 9.0, places=6)

    def test_ee06_dmos_divider_positive_vgs(self):
        result, q = self._q("EE06")
        self.assertEqual(result["status"], "SATURATION")
        self.assertAlmostEqual(q["vg_v"], 3.0, places=6)
        self.assertAlmostEqual(q["vgsq_v"], 0.7467943448, places=6)
        self.assertAlmostEqual(q["idq_ma"], 11.2660282760, places=5)
        self.assertAlmostEqual(q["vdsq_v"], 7.1137802068, places=5)

    def test_ee07_emos_fixed(self):
        result, q = self._q("EE07")
        self.assertEqual(result["status"], "SATURATION")
        self.assertAlmostEqual(q["vgsq_v"], 4.0, places=6)
        self.assertAlmostEqual(q["idq_ma"], 4.0, places=6)
        self.assertAlmostEqual(q["vdsq_v"], 7.0, places=6)

    def test_ee08_emos_divider(self):
        result, q = self._q("EE08")
        self.assertEqual(result["status"], "SATURATION")
        self.assertAlmostEqual(q["vg_v"], 5.0, places=6)
        self.assertAlmostEqual(q["vgsq_v"], 4.0, places=6)
        self.assertAlmostEqual(q["idq_ma"], 2.0, places=6)
        self.assertAlmostEqual(q["vdsq_v"], 10.0, places=6)

    def test_ee09_emos_drain_feedback(self):
        result, q = self._q("EE09")
        self.assertEqual(result["status"], "SATURATION")
        self.assertAlmostEqual(q["vgsq_v"], 4.0, places=6)
        self.assertAlmostEqual(q["idq_ma"], 4.0, places=6)
        self.assertAlmostEqual(q["vdsq_v"], 4.0, places=6)
        self.assertAlmostEqual(q["vg_v"], 4.0, places=6)
        self.assertAlmostEqual(q["vd_v"], 4.0, places=6)

    def test_steps_present_with_units(self):
        from src.analyzer import analyze_case

        result = analyze_case("EE02")
        self.assertGreaterEqual(len(result["steps"]), 4)
        details = " ".join(step["detail"] for step in result["steps"])
        self.assertIn("mA", details)
        self.assertIn("V", details)
        self.assertIn("Shockley", details)


class AnalyzerModelLimitsTests(unittest.TestCase):
    def test_emos_fixed_below_threshold_is_cutoff(self):
        from src.analyzer import analyze_case

        result = analyze_case("EE07", {"vg_v": 1.0})
        self.assertEqual(result["status"], "CUTOFF")
        self.assertTrue(result["valid_qpoint"])
        q = result["qpoint"]
        self.assertAlmostEqual(q["idq_ma"], 0.0, places=9)
        self.assertAlmostEqual(q["vgsq_v"], 1.0, places=6)
        self.assertAlmostEqual(q["vdsq_v"], 15.0, places=6)
        self.assertEqual(result["warnings"], [])

    def test_jfet_fixed_positive_vgs_is_invalid(self):
        from src.analyzer import analyze_case

        result = analyze_case("EE01", {"vg_v": 1.0})
        self.assertEqual(result["status"], "INVALID: INPUT")
        self.assertFalse(result["valid_qpoint"])
        self.assertIsNone(result["qpoint"])
        self.assertTrue(result["warnings"])

    def test_self_bias_low_vdd_warns_region_not_saturation(self):
        from src.analyzer import analyze_case

        result = analyze_case("EE02", {"vdd_v": 7.0})
        self.assertEqual(result["status"], "WARNING: MODEL_NOT_APPLICABLE")
        self.assertFalse(result["valid_qpoint"])
        self.assertTrue(result["warnings"])
        q = result["qpoint"]
        self.assertAlmostEqual(q["idq_ma"], 2.0, places=6)
        self.assertAlmostEqual(q["vdsq_v"], 1.0, places=6)
        self.assertLess(q["vds_margin_v"], 0.0)

    def test_jfet_divider_no_physical_root(self):
        from src.analyzer import analyze_case

        result = analyze_case("EE03", {"rs_kohm": 0.2})
        self.assertEqual(result["status"], "WARNING: NO_PHYSICAL_ROOT")
        self.assertFalse(result["valid_qpoint"])
        self.assertIsNone(result["qpoint"])
        self.assertTrue(result["warnings"])

    def test_invalid_input_raises_value_error(self):
        from src.analyzer import analyze_case

        with self.assertRaises(ValueError):
            analyze_case("EE02", {"vdd_v": -1})
        with self.assertRaises(ValueError):
            analyze_case("EE99")


class AnalyzerSensitivityTests(unittest.TestCase):
    def test_increase_rs_lowers_id(self):
        from src.analyzer import analyze_case

        q1 = analyze_case("EE02")["qpoint"]
        q2 = analyze_case("EE02", {"rs_kohm": 2.0})["qpoint"]
        self.assertAlmostEqual(q2["idq_ma"], 1.2192235936, places=5)
        self.assertAlmostEqual(q2["vgsq_v"], -2.4384471872, places=5)
        self.assertLess(q2["idq_ma"], q1["idq_ma"])
        self.assertLess(q2["vgsq_v"], q1["vgsq_v"])

    def test_increase_vt_lowers_id(self):
        from src.analyzer import analyze_case

        q1 = analyze_case("EE07")["qpoint"]
        q2 = analyze_case("EE07", {"vt_v": 3.0})["qpoint"]
        self.assertAlmostEqual(q2["idq_ma"], 1.0, places=6)
        self.assertLess(q2["idq_ma"], q1["idq_ma"])

    def test_rg_does_not_change_ideal_dc_q(self):
        from src.analyzer import analyze_case

        q1 = analyze_case("EE09")["qpoint"]
        q2 = analyze_case("EE09", {"rg_kohm": 10000.0})["qpoint"]
        for key in ("idq_ma", "vgsq_v", "vdsq_v", "vg_v"):
            self.assertAlmostEqual(q1[key], q2[key], places=9)


class GraphConsistencyTests(unittest.TestCase):
    def test_all_reference_cases_graph_matches_q(self):
        from src.analyzer import analyze_case
        from src.cases import CASE_DEFS, get_case, validate_params
        from src.fet_model import device_current

        for code in CASE_DEFS:
            result = analyze_case(code)
            q = result["qpoint"]
            self.assertIsNotNone(q, code)
            transfer = result["graphs"]["transfer"]
            load = result["graphs"]["load"]
            self.assertEqual(transfer["x_label"], "VGS (V)")
            self.assertEqual(transfer["y_label"], "ID (mA)")
            self.assertEqual(load["x_label"], "VDS (V)")
            self.assertEqual(load["y_label"], "ID (mA)")
            self.assertGreaterEqual(len(transfer["series"]), 2, code)
            self.assertGreaterEqual(len(load["series"]), 1, code)
            for series in transfer["series"] + load["series"]:
                self.assertGreaterEqual(len(series["points"]), 2, code)
            self.assertAlmostEqual(transfer["qpoint"][0], q["vgsq_v"], places=9)
            self.assertAlmostEqual(transfer["qpoint"][1], q["idq_ma"], places=9)
            self.assertAlmostEqual(load["qpoint"][0], q["vdsq_v"], places=9)
            self.assertAlmostEqual(load["qpoint"][1], q["idq_ma"], places=9)

            case = get_case(code)
            params = result["params"]
            validate_params(code, params)
            expected_id = device_current(case["family"], params, q["vgsq_v"])
            self.assertAlmostEqual(q["idq_ma"], expected_id, places=6)

            # Load line relation: VDS = VDD - ID*(RD + RS)
            r_total = params["rd_kohm"] + params.get("rs_kohm", 0.0)
            self.assertAlmostEqual(
                q["vdsq_v"],
                params["vdd_v"] - q["idq_ma"] * r_total,
                places=6,
            )
            # Q must be a point on the load-line segment in its domain.
            if result["status"] == "SATURATION":
                line = load["series"][0]["points"]
                x0, y0 = line[0]
                x1, y1 = line[1]
                if abs(x1 - x0) > 1e-12:
                    slope = (y1 - y0) / (x1 - x0)
                    self.assertAlmostEqual(
                        q["idq_ma"], y0 + slope * (q["vdsq_v"] - x0), places=6
                    )

    def test_cutoff_graph_includes_q_at_zero(self):
        from src.analyzer import analyze_case

        result = analyze_case("EE07", {"vg_v": 1.0})
        self.assertEqual(result["status"], "CUTOFF")
        self.assertAlmostEqual(result["graphs"]["transfer"]["qpoint"][1], 0.0)
        self.assertAlmostEqual(result["graphs"]["load"]["qpoint"][1], 0.0)


class WebApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import threading
        from src.web import create_server

        cls.server = create_server("127.0.0.1", 0)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    @property
    def base(self):
        return f"http://127.0.0.1:{self.port}"

    def _get(self, path):
        import urllib.request

        with urllib.request.urlopen(self.base + path, timeout=5) as response:
            return response.status, response.headers.get_content_type(), response.read()

    def _post(self, path, body: bytes):
        import json
        import urllib.error
        import urllib.request

        request = urllib.request.Request(
            self.base + path,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                return response.status, json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read().decode("utf-8"))

    def test_static_index_css_js(self):
        status, ctype, body = self._get("/")
        self.assertEqual(status, 200)
        self.assertEqual(ctype, "text/html")
        text = body.decode("utf-8")
        self.assertIn("FET Bias", text)
        self.assertIn("Q-Point", text)
        self.assertIn("สัญลักษณ์ N-channel", text)
        for path, expected_type in [("/styles.css", "text/css"), ("/app.js", "text/javascript")]:
            status, ctype, body = self._get(path)
            self.assertEqual(status, 200, path)
            self.assertEqual(ctype, expected_type, path)
            self.assertGreater(len(body), 100)
        # Schematic symbols must stay family-specific (JFET vs d-MOSFET vs e-MOSFET)
        _, _, js = self._get("/app.js")
        js_text = js.decode("utf-8")
        for token in ["function fetSymbol", "sch-channel", "sch-body", "sch-junction", "family === \"JFET\"", "family === \"d-MOSFET\""]:
            self.assertIn(token, js_text)
        # Math notation: subscripts, superscripts, and proper operators
        for token in ["MATH_SYMBOLS", "function mathHtml", "function mathSvg", "<sup>$1</sup>", "≤", "≥", "→"]:
            self.assertIn(token, js_text)
        _, _, css = self._get("/styles.css")
        css_text = css.decode("utf-8")
        for token in [".sch-channel", ".sch-body", ".sch-junction", ".math sub", ".math sup"]:
            self.assertIn(token, css_text)
        # Single-viewport dashboard layout: full-height shell + compact 9-column case strip
        for token in ["height: 100vh", "overflow: hidden", ".case-strip", "grid-template-columns: repeat(9"]:
            self.assertIn(token, css_text)

    def test_cases_endpoint_returns_nine(self):
        import json

        status, ctype, body = self._get("/api/cases")
        self.assertEqual(status, 200)
        data = json.loads(body.decode("utf-8"))
        self.assertEqual(len(data["cases"]), 9)
        self.assertEqual(data["cases"][0]["code"], "EE01")
        self.assertEqual(data["cases"][-1]["code"], "EE09")
        for case in data["cases"]:
            self.assertTrue(case["inputs"])
            self.assertEqual(set(case["defaults"]), {i["id"] for i in case["inputs"]})

    def test_analyze_endpoint_ee02_and_ee07_cutoff(self):
        import json

        status, data = self._post(
            "/api/analyze", json.dumps({"case": "EE02", "params": {}}).encode("utf-8")
        )
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "SATURATION")
        self.assertAlmostEqual(data["qpoint"]["idq_ma"], 2.0, places=6)

        status, data = self._post(
            "/api/analyze",
            json.dumps({"case": "EE07", "params": {"vg_v": 1}}).encode("utf-8"),
        )
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "CUTOFF")
        self.assertAlmostEqual(data["qpoint"]["idq_ma"], 0.0)

    def test_analyze_endpoint_invalid_and_malformed(self):
        import json

        status, data = self._post(
            "/api/analyze",
            json.dumps({"case": "EE02", "params": {"vdd_v": -1}}).encode("utf-8"),
        )
        self.assertEqual(status, 400)
        self.assertIn("error", data)

        status, data = self._post("/api/analyze", b"{not json")
        self.assertEqual(status, 400)
        self.assertIn("error", data)

        status, data = self._post(
            "/api/analyze", json.dumps({"case": "NOPE"}).encode("utf-8")
        )
        self.assertEqual(status, 400)
        self.assertIn("error", data)


if __name__ == "__main__":
    unittest.main()
