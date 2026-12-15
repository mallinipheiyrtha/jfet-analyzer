# JFET Analyzer PoC Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** CLI Python ที่คำนวณ N-channel JFET transfer curve 1 เส้น และ self-bias Q-point 1 จุด พร้อมหน่วยและ warning เมื่อแบบจำลองใช้ไม่ได้

**Architecture:** แยก pure calculation (`jfet_model`, `self_bias`) ออกจาก presentation (`cli`, `report`, `plot`) ใช้ระบบหน่วย mA/kΩ/V ตลอด และตรวจ region ด้วย `VDS >= VGS - VP`

**Tech Stack:** Python 3.12 (standard library) + matplotlib เท่านั้น

**Spec:** `docs/design.md`

## Global Constraints

- ระบบหน่วย **mA, kΩ, V** เท่านั้น; ชื่อตัวแปรลงท้ายด้วยหน่วย (`idss_ma`, `vp_v`, `vgs_v`, `vdsq_v`)
- `VP < 0` สำหรับ N-channel; ช่วงแบบจำลอง `VP <= VGS <= 0`; `VGS > 0` ต้อง error
- ห้ามเพิ่ม dependency นอกจาก matplotlib; ห้าม web/Flask/ngspice/pandas/scipy
- ฟังก์ชันคำนวณต้องไม่ print/plot/อ่าน input
- ห้ามแตะ repository BJT เดิม; ทำงานใน `jfet-analyzer` เท่านั้น
- ทุก Task ต้องรันได้จริงและ commit/push ก่อนไป Task ถัดไป

## Review Focus

1. `VGS == VP` (ขอบ cutoff) ต้องได้ `0.0` mA ไม่ติดลบ/NaN — เทสต์ใน Task 1
2. `RS <= 0` หรือค่าไม่ครบ ต้องได้ `ValueError` อ่านรู้เรื่อง ไม่ใช่ `ZeroDivisionError` — เทสต์ใน Task 2
3. `VDD` ต่ำจน `VDS < VGS - VP` ต้องขึ้น `WARNING: MODEL_NOT_APPLICABLE` ไม่ใช่ `SATURATION` — เทสต์ใน Task 2
4. `VGS > 0` ต้องถูกปฏิเสธ ไม่ extrapolate สมการ — เทสต์ใน Task 1
5. `n_points` น้อย/คี่ ต้องมีจุดแรก `VP` และจุดสุดท้าย `0` พอดี — เทสต์ใน Task 1

---

### Task 1: Transfer Model + Plot (Step 5)

**Files:**
- Create: `src/__init__.py`, `tests/__init__.py`, `.gitignore`
- Create: `src/jfet_model.py`, `src/plot.py`, `src/cli.py`
- Test: `tests/test_jfet_model.py`

**Interfaces:**
- Produces: `shockley_id(idss_ma: float, vp_v: float, vgs_v: float) -> float` (mA; `ValueError` ถ้า `idss_ma<=0`, `vp_v>=0`, `vgs_v>0`; คืน `0.0` ถ้า `vgs_v<=vp_v`)
- Produces: `transfer_curve(idss_ma: float, vp_v: float, n_points: int = 101) -> list[tuple[float, float]]` (คืน `(VGS_V, ID_mA)`; `n_points>=2`)
- Produces: `render_curve(points: list[tuple[float, float]], out_path: str, qpoint: dict | None = None) -> str` (บันทึก PNG, คืน path)
- Produces CLI: `python -m src.cli --idss 8 --vp -4 --n 101 --out outputs/transfer_curve.png`

- [ ] **Step 1: เขียนเทสต์ที่ยังไม่ผ่าน** ใน `tests/test_jfet_model.py`

```python
from src.jfet_model import shockley_id, transfer_curve

def approx(a, b, tol=1e-9):
    return abs(a - b) <= tol

assert approx(shockley_id(8, -4, 0), 8.0)
assert approx(shockley_id(8, -4, -4), 0.0)          # boundary: cutoff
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
```

- [ ] **Step 2: รันเทสต์ให้เห็นว่าล้มเหลว**

Run: `python -m tests.test_jfet_model`
Expected: `ModuleNotFoundError: No module named 'src.jfet_model'`

- [ ] **Step 3: สร้าง `src/jfet_model.py` ตาม signature ข้างบน**

หลักการ: validate `idss_ma > 0`, `vp_v < 0`, `vgs_v <= 0` ก่อน; `vgs_v <= vp_v` คืน `0.0`; ไม่งั้น `idss_ma * (1 - vgs_v / vp_v) ** 2`; `transfer_curve` ใช้ `n_points` จุดแบบ inclusive จาก `vp_v` ถึง `0.0`

- [ ] **Step 4: รันเทสต์ให้ผ่าน**

Run: `python -m tests.test_jfet_model`
Expected: `test_jfet_model: PASS`

- [ ] **Step 5: สร้าง `src/plot.py` และ `src/cli.py` (transfer only)**

`render_curve` ใช้ `matplotlib.use("Agg")`, แกน x `VGS (V)`, แกน y `ID (mA)`, grid, ถ้ามี `qpoint` ให้ scatter + annotate; `cli` ใช้ `argparse` (`--idss 8`, `--vp -4`, `--n 101`, `--out outputs/transfer_curve.png`), เรียก `transfer_curve` แล้ว `render_curve`, print `saved: <path>`; จับ `ValueError` พิมพ์ `ERROR: ...` แล้ว `sys.exit(2)`

- [ ] **Step 6: รันจริงและตรวจกราฟ**

Run: `python -m src.cli --idss 8 --vp -4 --out outputs/transfer_curve.png`
Expected: `saved: outputs/transfer_curve.png` และไฟล์มีอยู่จริง

- [ ] **Step 7: Commit + push (Step 5)**

```bash
git add .gitignore src tests outputs/transfer_curve.png
git commit -m "lab5 step5: transfer model, CLI, and transfer curve plot"
git push origin main
```

---

### Task 2: Self-Bias Solver + Region Check (Step 6)

**Files:**
- Create: `src/self_bias.py`, `src/report.py`
- Modify: `src/cli.py`, `src/plot.py` (รับ qpoint)
- Test: `tests/test_self_bias.py`

**Interfaces:**
- Consumes: `shockley_id` จาก Task 1
- Produces: `solve_qpoint(vdd_v: float, rd_kohm: float, rs_kohm: float, idss_ma: float, vp_v: float) -> dict` โดยมี key `idq_ma`, `vgsq_v`, `vdsq_v`, `status`, `warnings` (`warnings` เป็น `list[str]`)
- Produces: `format_results(params: dict, qpoint: dict) -> str` (ตารางข้อความพร้อมหน่วย)
- Produces CLI เพิ่ม `--vdd 15 --rd 2 --rs 1`

- [ ] **Step 1: เขียนเทสต์ที่ยังไม่ผ่าน** ใน `tests/test_self_bias.py`

```python
from src.jfet_model import shockley_id
from src.self_bias import solve_qpoint

def approx(a, b, tol=1e-6):
    return abs(a - b) <= tol

q = solve_qpoint(15, 2, 1, 8, -4)
assert approx(q["vgsq_v"], -2.0) and approx(q["idq_ma"], 2.0)
assert approx(q["vdsq_v"], 9.0)
assert q["status"] == "SATURATION" and q["warnings"] == []
assert approx(shockley_id(8, -4, q["vgsq_v"]), -q["vgsq_v"] / 1.0, 1e-9)

q5 = solve_qpoint(6, 2, 1, 8, -4)
assert approx(q5["idq_ma"], 2.0) and approx(q5["vdsq_v"], 0.0)
assert q5["status"] == "WARNING: MODEL_NOT_APPLICABLE" and len(q5["warnings"]) >= 1

for bad in [(15, 2, 0, 8, -4), (15, 2, -1, 8, -4), (0, 2, 1, 8, -4), (15, -1, 1, 8, -4)]:
    try:
        solve_qpoint(*bad)
        raise AssertionError(f"expected ValueError for {bad}")
    except ValueError:
        pass

print("test_self_bias: PASS")
```

- [ ] **Step 2: รันเทสต์ให้เห็นว่าล้มเหลว**

Run: `python -m tests.test_self_bias`
Expected: `ModuleNotFoundError: No module named 'src.self_bias'`

- [ ] **Step 3: สร้าง `src/self_bias.py`**

validate `vdd_v > 0`, `rd_kohm >= 0`, `rs_kohm > 0`, `idss_ma > 0`, `vp_v < 0`; bisection `f(vgs) = shockley_id(...) - (-vgs / rs_kohm)` บน `[vp_v, 0.0]` 200 รอบ หรือจน `|hi-lo| < 1e-12`; ถ้า `f(lo) * f(hi) > 0` ให้ `ValueError("no physical self-bias root in [VP, 0]")`; คำนวณ `vdsq_v = vdd_v - idq_ma * (rd_kohm + rs_kohm)`; classify: `CUTOFF` ถ้า `vgsq_v <= vp_v`, `SATURATION` ถ้า `vdsq_v >= vgsq_v - vp_v`, ไม่งั้น `WARNING: MODEL_NOT_APPLICABLE` + warning string ที่ระบุค่า `VDS` และ `VGS - VP`

- [ ] **Step 4: รันเทสต์ให้ผ่าน**

Run: `python -m tests.test_self_bias`
Expected: `test_self_bias: PASS`

- [ ] **Step 5: สร้าง `src/report.py` และต่อ CLI/plot**

`format_results` คืนข้อความหลายบรรทัด: `IDSS`, `VP`, `VDD`, `RD`, `RS`, แล้ว `IDQ [mA]`, `VGSQ [V]`, `VDSQ [V]`, `Region`, `Warnings`; CLI เรียก `solve_qpoint` + `format_results` + `render_curve(..., qpoint=q)` และ print ทั้งตาราง

- [ ] **Step 6: รันเคสปกติและเคส warning**

Run: `python -m src.cli --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1 --out outputs/transfer_curve.png`
Expected: `IDQ=2.000`, `VGSQ=-2.000`, `VDSQ=9.000`, `SATURATION`

Run: `python -m src.cli --idss 8 --vp -4 --vdd 6 --rd 2 --rs 1 --out outputs/transfer_curve_vdd6.png`
Expected: `VDSQ=0.000`, `WARNING: MODEL_NOT_APPLICABLE`

- [ ] **Step 7: Commit + push (Step 6)**

```bash
git add src tests outputs
git commit -m "lab5 step6: self-bias solver with physical root and region check"
git push origin main
```

---

### Task 3: Validation Record (Step 7)

**Files:**
- Create: `docs/validation.md`

**Interfaces:**
- Consumes: CLI จาก Task 2

- [ ] **Step 1: รัน 6 เคสและจดผลจริง**

รันคำสั่งเดียวกับ Task 2 (J1–J5) และเคสอินพุตผิด (J6: `--vp 1` และ `--idss 0`) แล้วคัดลอก stdout จริง

- [ ] **Step 2: เขียน `docs/validation.md`**

ตาราง `Case | Input | Expected | Observed | PASS/FAIL` อย่างน้อย 6 แถว; แสดงการแทนค่า Shockley 1 กรณี (J3: `ID = 8(1-(-2/-4))^2 = 2 mA`) และ self-bias 1 กรณี (J4: `VGS = -ID*RS`, `VGSQ=-2 V`, `IDQ=2 mA`, `VDSQ=15-2*(2+1)=9 V`, `9 >= -2-(-4)=2` → SATURATION); อธิบายการเลือกราก: bisection ใน `[VP,0]` ให้รากเดียวทางฟิสิกส์

- [ ] **Step 3: ตรวจว่า ≥ 4 แถวและมีทั้ง transfer/self-bias/warning**

Run: `python -c "from pathlib import Path; t=Path('docs/validation.md').read_text(encoding='utf-8'); print(t.count('| J'))"`
Expected: `>= 4`

- [ ] **Step 4: Commit + push (Step 7)**

```bash
git add docs/validation.md
git commit -m "lab5 step7: validation cases against hand calculations"
git push origin main
```

---

### Task 4: README + Submission (Step 8)

**Files:**
- Modify: `README.md`

- [ ] **Step 1: เขียน README**

ประกอบด้วย: วัตถุประสงค์, โครงสร้าง repo, วิธีติดตั้ง (`python -m pip install matplotlib`), คำสั่งรันตัวอย่าง (normal + warning + invalid), ตัวอย่าง output จริง, หน่วย mA/kΩ/V, ข้อจำกัดแบบจำลอง (saturation, `VP<=VGS<=0`, ไม่ใช่การรับประกันฮาร์ดแวร์)

- [ ] **Step 2: ตรวจ checklist ใบงาน**

ครบ: repo ใหม่ + README, `docs/ideas.md`, `docs/design.md` + diagram, transfer model + self-bias, กราฟมีหน่วย, `docs/validation.md` ≥ 4 cases

- [ ] **Step 3: Commit + push + บันทึก SHA**

```bash
git add README.md
git commit -m "lab5 step8: README, run instructions, and submission notes"
git push origin main
git rev-parse HEAD
```

Expected: push สำเร็จและได้ SHA 40 ตัว

---

## Self-Review

- **Spec coverage:** FR-01→Task1, FR-02→Task1, FR-03→Task1/2, FR-04→Task2, FR-05→Task2, FR-06→Task1/2, FR-07→Task1/2; NFR-01..05→Global Constraints; AC-01..07→Task1/2 tests + Task3
- **Step scan:** ทุก step มีคำสั่งหรือ signature ที่ลงมือได้ทันที; ไม่มี "handle edge cases" ลอย ๆ
- **Type consistency:** `idq_ma`, `vgsq_v`, `vdsq_v`, `status`, `warnings` ใช้ตรงกันทุก Task; `render_curve(..., qpoint=...)` ตรงกัน
- **Review Focus:** ทั้ง 5 ข้อมีเทสต์ใน Task 1/2 ตามที่ระบุ
- **Proportion:** แผนสั้นกว่า spec เล็กน้อย ไม่มี body ของ implementation ที่ไม่จำเป็น
