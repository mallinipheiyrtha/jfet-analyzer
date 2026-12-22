# Lab 06 FET Bias & Q-Point Analyzer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** ต่อยอด `jfet-analyzer` จาก Lab 5 เป็น Web Application วิเคราะห์ DC Q-point ของ N-channel FET 3 ตระกูล ครบ EE01–EE09 พร้อมกราฟ Transfer/Bias และ Drain Load Line

**Architecture:** คง pure Python calculation core เดิมไว้ แล้วเพิ่ม `fet_model.py` + `cases.py` + `analyzer.py` สำหรับ 9 กรณี; `web.py` เป็น stdlib HTTP server ให้บริการหน้า static และ JSON API; frontend เป็น vanilla HTML/CSS/JS + SVG graph/schematic

**Tech Stack:** Python 3.12 standard library (unittest, http.server, json) + vanilla JS/CSS/SVG; matplotlib คงไว้เฉพาะ CLI Lab 5

**Spec:** `docs/superpowers/specs/2026-12-22-lab06-fet-bias-analyzer-design.md`

## Global Constraints

- หน่วยภายใน V, kΩ, mA; `K` เป็น mA/V²
- `VP < 0`, `IDSS > 0`, `VT > 0`, `K > 0`
- JFET มี `VP <= VGS <= 0`; d-MOSFET ใช้ Shockley ได้รวม `VGS > 0`; e-MOSFET ใช้ `K(VGS-VT)²` และ Cutoff เมื่อ `VGS <= VT`
- Region check: Shockley `VDS >= VGS - VP`; e-MOSFET `VDS >= VGS - VT`
- ห้ามเพิ่ม dependency; คง CLI/เทสต์ Lab 5 เดิม
- pure functions ต้องไม่ทำ I/O; ผลกราฟ/Q/สถานะต้องมาจากผลคำนวณชุดเดียวกัน
- `RG` ใน Self/Feedback ไม่เปลี่ยน Q ในอุดมคติ DC (`IG ≈ 0`)

## Review Focus

1. `VGS == VP` / `VGS == VT` ขอบ Cutoff ต้องได้ `ID = 0` ไม่ติดลบ/NaN — Task 1
2. `RS <= 0` ใน Self-Bias หรือ `R1/R2 <= 0` ต้องได้ `ValueError` ไม่ใช่ `ZeroDivisionError` — Task 1/2
3. JFET Fixed ที่ `VG > 0` ต้องเป็น `INVALID: INPUT` ไม่ extrapolate Shockley — Task 2
4. `VDS < VGS - VP` หรือ `VDS < VGS - VT` ต้องเป็น `WARNING: MODEL_NOT_APPLICABLE` ไม่ใช่ SATURATION — Task 2
5. เปลี่ยน `RS`, `VT`, `VDD` แล้ว Q/กราฟต้องเปลี่ยนตามอินพุตใหม่ ไม่ค้างค่าเดิม — Task 2/3
6. กราฟ Transfer/Bias ต้องตัดกันที่ Q และ Q อยู่บน Drain Load Line — Task 2/3
7. `RG` เปลี่ยนค่าใน EE02/EE09 ต้องไม่เปลี่ยน Q (ideal DC) — Task 2

---

### Task 1: Unified Device Model + Case Metadata

**Files:**
- Create: `src/fet_model.py`
- Create: `src/cases.py`
- Test: `tests/test_lab6_analyzer.py` (device/case tests first)

**Interfaces:**
- Produces `src/fet_model.py`: `shockley_id(idss_ma: float, vp_v: float, vgs_v: float, allow_positive: bool = False) -> float`; `emos_id(k_ma_v2: float, vt_v: float, vgs_v: float) -> float`; `device_current(family: str, params: dict, vgs_v: float) -> float`; `transfer_curve(family: str, params: dict, vgs_min: float, vgs_max: float, n_points: int = 121) -> list[tuple[float, float]]`
- Produces `src/cases.py`: `CASE_DEFS: dict[str, dict]` 9 รายการ EE01–EE09; `get_case(code: str) -> dict`; `normalize_params(code: str, raw: dict) -> dict`; `validate_params(code: str, params: dict) -> None`

- [ ] **Step 1: เขียน failing tests** ใน `tests/test_lab6_analyzer.py` ครอบคลุม:
  - Shockley: `TP=-4, IDSS=8`: `VGS=0 → 8`, `VGS=-4 → 0`, `VGS=-2 → 2`, `allow_positive=False` + `VGS=0.5 → ValueError`, `allow_positive=True` + `VGS=+1 → 12.5`
  - e-MOS: `VT=2,K=1`: `VGS=2 → 0`, `VGS=1 → 0`, `VGS=4 → 4`
  - `CASE_DEFS` มีครบ 9 codes และทุกกรณีมี `family`, `bias`, `inputs`, `defaults`
  - `validate_params` ปฏิเสธ `VDD<=0`, `RD<0`, self `RS<=0`, divider `R1<=0`, `K<=0`, `VT<=0`

- [ ] **Step 2: Run tests** `python -m unittest tests.test_lab6_analyzer -v` → FAIL (module missing)

- [ ] **Step 3: Implement** `src/fet_model.py` และ `src/cases.py` ตาม Interfaces; ใส่ default ครบจากใบงาน (EE01 VG=-2, EE05 ใช้ชุด EE02, EE09 RG=1000 kΩ)

- [ ] **Step 4: Run tests** → PASS

- [ ] **Step 5: Commit** `git add src/fet_model.py src/cases.py tests/test_lab6_analyzer.py && git commit -m "lab6: add unified FET device model and EE01-EE09 case metadata"`

---

### Task 2: Pure Analyzer for EE01–EE09 + Graphs + Equations

**Files:**
- Create: `src/analyzer.py`
- Modify: `tests/test_lab6_analyzer.py`

**Interfaces:**
- Consumes `src/fet_model.py` (`device_current`, `transfer_curve`), `src/cases.py` (`get_case`, `normalize_params`, `validate_params`)
- Produces `analyze_case(case_code: str, raw_params: dict | None = None) -> dict`:
  - keys: `case`, `params`, `status`, `valid_qpoint`, `warnings`, `qpoint` (dict or None), `graphs` (`transfer`, `load`), `steps` (list of dict `{"label", "detail"}`), `schematic` (`family`, `bias`)
  - qpoint keys: `idq_ma`, `vgsq_v`, `vdsq_v`, `vg_v`, `vs_v`, `vd_v`, `region_limit_v`, `vds_margin_v`
  - statuses: `SATURATION`, `CUTOFF`, `WARNING: MODEL_NOT_APPLICABLE`, `WARNING: NO_PHYSICAL_ROOT`, `INVALID: INPUT`

- [ ] **Step 1: เพิ่ม failing tests** สำหรับ:
  - EE01: `IDQ=2, VGSQ=-2, VDSQ=11, VD=11, VS=0, VG=-2, SATURATION`
  - EE02: `IDQ=2, VGSQ=-2, VDSQ=9, VG=0, VS=2, VD=11, SATURATION`
  - EE03: `VGSQ≈-1.1270, IDQ≈4.1270, VDSQ≈6.7460`, `VG=3` และเลือก physical root
  - EE04: `VGSQ=1, IDQ=12.5, VDSQ=8.75, SATURATION`
  - EE05: เหมือน EE02
  - EE06: `VGSQ≈0.7468, IDQ≈11.266, VDSQ≈7.114`, `VG=3`, `VGS>0` ใช้ได้
  - EE07: `VGSQ=4, IDQ=4, VDSQ=7, SATURATION`; เปลี่ยน `vg_v=1` → `CUTOFF`, `IDQ=0`
  - EE08: `VGSQ=4, IDQ=2, VDSQ=10, VG=5, SATURATION`
  - EE09: `VGSQ=4, IDQ=4, VDSQ=4, VG=4, VD=4, SATURATION`
  - EE02 `vdd=7` → `WARNING: MODEL_NOT_APPLICABLE`, `valid_qpoint=False`, warning non-empty
  - EE01 `vg_v=1` → `INVALID: INPUT`, `qpoint is None`
  - EE03 `rs_kohm=0.2` → `WARNING: NO_PHYSICAL_ROOT`, `qpoint is None`
  - sensitivity: EE02 `rs=2` → `IDQ≈1.219, VGSQ≈-2.438 < -2`; EE07 `vt=3` → `IDQ=1`; EE09 `rg=10000` ให้ Q เดิม
  - graph consistency ทุกกรณีที่ valid/cutoff: `graphs.transfer.qpoint == [vgsq, idq]`, `graphs.load.qpoint == [vdsq, idq]`; device/bias series non-empty; Q อยู่บน load line ภายใน 1e-6 และ load line ใช้ `VDS = VDD - ID*(RD+RS)`

- [ ] **Step 2: Run tests** → FAIL

- [ ] **Step 3: Implement** `src/analyzer.py`:
  - bisection `_bisect` บนช่วงฟิสิกส์, ตรวจ sign change
  - cutoff/feedback/direct/divider ตาม design §5
  - helper `_finalize_qpoint` คำนวณ node voltages, region limit, margin, status/warnings
  - graph builders สำหรับ `transfer` (device curve + bias line, shared VGS/ID axes, qpoint) และ `load` (load line + qpoint)
  - `steps` มี device model, bias relation, device substitution, node voltages, region check
  - `analyze_case` normalize + validate แล้วคืนผล; `ValueError` สำหรับ input ผิดรูป/ผิดช่วง

- [ ] **Step 4: Run tests** → PASS

- [ ] **Step 5: Commit** `git add src/analyzer.py tests/test_lab6_analyzer.py && git commit -m "lab6: add analyzer for all nine FET bias cases with graphs and equation steps"`

---

### Task 3: Web Server, UI, SVG Graphs, Schematic

**Files:**
- Create: `src/web.py`
- Create: `src/static/index.html`, `src/static/styles.css`, `src/static/app.js`
- Modify: `tests/test_lab6_analyzer.py`

**Interfaces:**
- Produces `src/web.py`: `create_server(host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer`; `main(argv: list[str] | None = None) -> int`
- Routes: `GET /`, `GET /styles.css`, `GET /app.js`, `GET /api/cases`, `POST /api/analyze`
- `POST /api/analyze` body `{"case": "EE02", "params": {...}}`; 200 JSON = `analyze_case` result; 400 JSON `{"error": "..."}` เมื่อ `ValueError`

- [ ] **Step 1: เพิ่ม failing tests**:
  - `create_server("127.0.0.1", 0)` รันใน thread; GET `/` → 200 + `text/html` + มี `FET`; GET `/styles.css`, `/app.js` → 200; GET `/api/cases` → 9 cases; POST `/api/analyze` EE02 → 200 + `status == "SATURATION"` + `idq_ma ≈ 2`; POST กรณี `vdd=-1` → 400 JSON error; POST malformed JSON → 400
- [ ] **Step 2: Run tests** → FAIL
- [ ] **Step 3: Implement** stdlib `ThreadingHTTPServer` + `BaseHTTPRequestHandler`; static files จาก `Path(__file__).parent / "static"`; JSON parsing/errors; `main` parse `--host`, `--port`; print URL
- [ ] **Step 4: Implement UI**:
  - `index.html`: header, case selector, parameter form, schematic panel, results/Q cards, warnings, equations, two SVG graph panels
  - `styles.css`: responsive 2-column layout, modern readable Thai typography, color-coded status
  - `app.js`: load `/api/cases`, render 9 case buttons, dynamic inputs with units and reset, debounce POST `/api/analyze`, update status/warnings/Q/steps, generic SVG line chart (axes, ticks, grid, series, Q marker + dashed projections, legend), schematic SVG per `family`/`bias` with distinct JFET/MOSFET symbols and correct resistors/wiring
- [ ] **Step 5: Run tests + manual smoke** `python -m unittest tests.test_lab6_analyzer -v` → PASS
- [ ] **Step 6: Commit** `git add src/web.py src/static tests/test_lab6_analyzer.py && git commit -m "lab6: add stdlib web server and interactive FET bias analyzer UI"`

---

### Task 4: Lab 05 Regression, Evidence Doc, README, Final Verification

**Files:**
- Modify: `README.md`
- Create: `docs/lab6-validation.md`
- Possibly update `docs/lab6-validation.md` via computed results

- [ ] **Step 1: Run Lab 5 tests** `python -m tests.test_jfet_model`, `python -m tests.test_self_bias`, `python -m tests.test_input_contract`, `python -m src.cli --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1 --out outputs/transfer_curve.png` → PASS
- [ ] **Step 2: Generate evidence table** รัน `analyze_case` ทั้ง EE01–EE09 แล้วเขียน `docs/lab6-validation.md`:
  - ตาราง Coverage + Q-point/status/units
  - Equation consistency อย่างน้อย 3 ตัวอย่างครบ 3 families (EE02, EE04, EE07/EE08/EE09)
  - Sensitivity: EE02 เปลี่ยน RS 1→2, EE07 เปลี่ยน VT 2→3, EE09 เปลี่ยน RG
  - Model limits: EE07 VG=1 Cutoff, EE02 VDD=7 warning, EE01 VG=1 invalid, EE03 RS=0.2 no root
  - Graph consistency note
- [ ] **Step 3: Update README** เป็น Lab 06: ฟีเจอร์, วิธีติดตั้ง/รัน `python -m src.web --port 8000`, URL, ตาราง EE01–EE09, วิธีทดสอบ, ลิงก์ design/plan/validation; เก็บส่วน Lab 5 CLI ไว้
- [ ] **Step 4: Final verification** รัน unittest Lab 6 + Lab 5 tests + CLI + HTTP smoke test (start server, GET `/`, POST analyze) → PASS
- [ ] **Step 5: Commit** `git add README.md docs/lab6-validation.md && git commit -m "lab6: document validation evidence and web app usage"`

---

## Self-Review

- **Spec coverage:** device model (Task 1), 9 cases/solver/region/graphs/equations (Task 2), web UI/API/SVG/schematic (Task 3), evidence/README/regression (Task 4) — ครบ ER-01..ER-06
- **Type consistency:** `analyze_case(case_code, raw_params) -> dict`, qpoint keys และ graph keys ใช้ตรงกันใน Task 2/3
- **Review Focus:** ทุกข้อมีเทสต์ใน Task 1/2/3
