# FET Bias & Q-Point Analyzer — ENG29 2121 Lab 06

Web Application สำหรับวิเคราะห์ **DC Q-point** ของ N-channel FET สามตระกูล
(**JFET, d-MOSFET, e-MOSFET**) ผ่านวงจรไบอัสทั้งสี่แบบที่เรียนใน Engineering Electronics
ครอบคลุม **EE01–EE09** ต่อยอดจากโปรเจกต์ JFET Analyzer ของ Lab 5

ออกแบบ Web UI เองด้วย HTML/CSS/JavaScript + SVG โดยใช้ Python standard library
เป็นทั้ง calculation core และ HTTP server ไม่ต้องติดตั้ง framework เพิ่ม

## ฟีเจอร์หลัก

- เลือกได้ครบ 9 กรณี EE01–EE09 พร้อมค่าเริ่มต้นตามใบงาน
- แก้ไขพารามิเตอร์แล้วคำนวณ Q-point ใหม่ตามอินพุตปัจจุบัน (ER-01)
- รายงาน `IDQ`, `VGSQ`, `VDSQ`, `VG`, `VS`, `VD` พร้อมหน่วย V / mA / kΩ (ER-03)
- ตรวจ Operating Region และสถานะ `SATURATION`, `CUTOFF`, `WARNING`, `INVALID` (ER-02)
- แสดงสมการอุปกรณ์ สมการไบอัส การแทนค่า และเหตุผลของสถานะ (ER-06)
- กราฟ SVG สองชุด:
  1. **Transfer Characteristic × Bias Line** บนแกน `VGS (V)` / `ID (mA)` พร้อม Q-point
  2. **DC Drain Load Line** บนแกน `VDS (V)` / `ID (mA)` พร้อม Q-point (ER-04)
- Schematic SVG ใช้สัญลักษณ์ N-channel มาตรฐานและแยกตระกูลชัดเจน — JFET (ลูกศรที่ Gate ชี้เข้า Channel), d-MOSFET (Channel ต่อเนื่อง), e-MOSFET (Channel ขาด 3 ส่วน) — MOSFET มี Body arrow ต่อลง Source พร้อม topology และค่าอุปกรณ์จริง (ER-05)
- ไม่มี dependency เพิ่มจาก Lab 5 (matplotlib ยังคงใช้เฉพาะ CLI เดิม)

## วิธีติดตั้งและเปิดระบบ

ต้องใช้ **Python 3.10+** (ทดสอบบน Python 3.12) และไม่ต้องติดตั้งแพ็กเกจเพิ่มสำหรับ Web UI

```bash
python -m src.web --port 8000
```

เปิด browser ที่ <http://127.0.0.1:8000/> แล้วเลือกกรณี EE01–EE09 ปรับค่าในฟอร์ม
ระบบจะอัปเดต Q-point สมการ และกราฟอัตโนมัติ (กดปุ่ม **วิเคราะห์** หรือ **รีเซ็ตค่าเริ่มต้น** ได้)

กำหนด host/port เองได้:

```bash
python -m src.web --host 0.0.0.0 --port 8080
```

## ตารางกรณี EE01–EE09

| Case | FET | วงจรไบอัส | ค่าเริ่มต้น (V, kΩ, mA) |
|---|---|---|---|
| EE01 | JFET | Fixed Bias | VDD=15, RD=2, VG=-2, IDSS=8, VP=-4 |
| EE02 | JFET | Self-Bias | VDD=15, RD=2, RS=1, RG=1000, IDSS=8, VP=-4 |
| EE03 | JFET | Voltage Divider | VDD=15, RD=1, RS=1, R1=400, R2=100, IDSS=8, VP=-4 |
| EE04 | d-MOSFET | Fixed Bias | VDD=15, RD=0.5, VG=+1, IDSS=8, VP=-4 |
| EE05 | d-MOSFET | Self-Bias | VDD=15, RD=2, RS=1, RG=1000, IDSS=8, VP=-4 |
| EE06 | d-MOSFET | Voltage Divider | VDD=15, RD=0.5, RS=0.2, R1=400, R2=100, IDSS=8, VP=-4 |
| EE07 | e-MOSFET | Fixed Bias | VDD=15, RD=2, VG=4, VT=2, K=1 |
| EE08 | e-MOSFET | Voltage Divider | VDD=15, RD=2, RS=0.5, R1=200, R2=100, VT=2, K=0.5 |
| EE09 | e-MOSFET | Drain-to-Gate Feedback | VDD=12, RD=2, RG=1000, VT=2, K=1 |

## สมการและแบบจำลอง

- JFET / d-MOSFET: `ID = IDSS (1 - VGS/VP)^2`; `VP < 0`, `IDSS > 0`
  - JFET: `VP <= VGS <= 0` (ถ้า `VG > 0` รายงาน `INVALID: INPUT`)
  - d-MOSFET: ใช้ได้รวม `VGS > 0`
- e-MOSFET: `ID = K (VGS - VT)^2` เมื่อ `VGS > VT`; `VGS <= VT` เป็น `CUTOFF`
- Bias relations:
  - Fixed: `VGS = VG` (Source grounded)
  - Self: `VG = 0`, `VGS = -ID·RS`
  - Divider: `VG = VDD·R2/(R1+R2)`, `VGS = VG - ID·RS`
  - Drain-to-Gate Feedback: `VG = VD = VDD - ID·RD`, `VGS = VG` (`IG ≈ 0`)
- Node voltages: `VS = ID·RS`, `VD = VDD - ID·RD`, `VDS = VD - VS`
- Region check:
  - JFET / d-MOSFET: `VDS >= VGS - VP`
  - e-MOSFET: `VDS >= VGS - VT`
  - ถ้าไม่ผ่าน: `WARNING: MODEL_NOT_APPLICABLE` (แสดง candidate Q พร้อมเตือน ไม่ยืนยันว่าใช้ได้)
- `RG` ใน Self/Feedback ไม่มีผลต่อ Q ในอุดมคติ DC เพราะ `IG ≈ 0`

**ข้อจำกัด:** เป็นแบบจำลอง DC อุดมคติ ไม่รวม self-heating, leakage, capacitance,
ความถี่สูง, noise, ohmic/triode region หรือการกระจายตัวของอุปกรณ์จริง

## โครงสร้างโปรเจกต์

```text
jfet-analyzer/
├── src/
│   ├── fet_model.py       # pure: Shockley + e-MOSFET square-law + cutoff (Lab 6)
│   ├── cases.py           # metadata/defaults/validation EE01–EE09
│   ├── analyzer.py        # pure: solver, region check, steps, graph data
│   ├── web.py             # stdlib ThreadingHTTPServer + JSON API + paths
│   ├── static/
│   │   ├── index.html     # Web UI
│   │   ├── styles.css
│   │   └── app.js         # form, API calls, SVG charts & schematic
│   ├── jfet_model.py      # Lab 5 legacy CLI model
│   ├── self_bias.py       # Lab 5 legacy self-bias solver
│   ├── report.py          # Lab 5 report formatter
│   ├── plot.py            # Lab 5 matplotlib plot
│   └── cli.py             # Lab 5 legacy CLI (kept working)
├── tests/
│   ├── test_lab6_analyzer.py   # 30 unittest: models, 9 cases, graphs, API
│   ├── test_jfet_model.py      # Lab 5 regression
│   ├── test_self_bias.py       # Lab 5 regression
│   └── test_input_contract.py  # Lab 5 regression
├── docs/
│   ├── lab6-validation.md      # หลักฐาน EE01–EE09, sensitivity, model limits
│   ├── design.md               # Lab 5 design
│   └── superpowers/
│       ├── specs/2026-12-22-lab06-fet-bias-analyzer-design.md
│       └── plans/2026-12-22-lab06-fet-bias-analyzer.md
└── outputs/                    # PNG จาก Lab 5 CLI
```

## การทดสอบ

```bash
# Lab 6: models, analyzer, EE01–EE09, graph consistency, HTTP API
python -m unittest tests.test_lab6_analyzer -v

# Lab 5 regression (ยังต้องผ่านทั้งหมด)
python -m tests.test_jfet_model
python -m tests.test_self_bias
python -m tests.test_input_contract
```

ผลที่คาดหวัง: unittest 30 tests ผ่านทั้งหมด และ Lab 5 ทั้งสามคำสั่งพิมพ์ `PASS`

## Lab 5 CLI เดิม (ยังใช้งานได้)

ต้องมี `matplotlib` สำหรับ CLI เดิม:

```bash
python -m pip install matplotlib
python -m src.cli --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1 --out outputs/transfer_curve.png
```

ผลลัพธ์ JFET Self-Bias เดิม: `IDQ=2.000 mA, VGSQ=-2.000 V, VDSQ=9.000 V, SATURATION`
รายละเอียดแบบจำลองและ acceptance criteria ของ Lab 5 อยู่ใน [`docs/design.md`](docs/design.md)
และ [`docs/validation.md`](docs/validation.md)

## เอกสาร Lab 06

- Design: [`docs/superpowers/specs/2026-12-22-lab06-fet-bias-analyzer-design.md`](docs/superpowers/specs/2026-12-22-lab06-fet-bias-analyzer-design.md)
- Implementation plan: [`docs/superpowers/plans/2026-12-22-lab06-fet-bias-analyzer.md`](docs/superpowers/plans/2026-12-22-lab06-fet-bias-analyzer.md)
- Validation evidence: [`docs/lab6-validation.md`](docs/lab6-validation.md)
