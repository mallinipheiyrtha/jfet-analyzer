# jfet-analyzer

เครื่องมือ Python ขนาดเล็กสำหรับวิเคราะห์ **N-channel JFET** แบบ DC:
คำนวณ Transfer Characteristic ตามสมการ Shockley และหา **Self-Bias Q-point**
พร้อมหน่วยและคำเตือนเมื่อแบบจำลองใช้ไม่ได้

Lab 05 — ENG29 2121 (งานเดี่ยว)

## ทำอะไรได้

- รับ `IDSS`, `VP` แล้วสร้างกราฟ Transfer Curve `ID (mA)` vs `VGS (V)` 1 เส้น
- รับ `VDD`, `RD`, `RS` แล้วแก้สมการ self-bias (`VGS = -ID*RS`) ร่วมกับ Shockley
- รายงาน `IDQ`, `VGSQ`, `VDSQ` และสถานะ `SATURATION` / `CUTOFF` / `WARNING: MODEL_NOT_APPLICABLE`
- แสดงรายละเอียด Q-point: `VG`, `VS`, `VD`, `VDS margin`, `ID/IDSS`, `gm0`, `gm`, `PD`
- กราฟมีกล่องสรุป Q-point (`VGSQ`, `IDQ`, `VDSQ`, `gm`, `PD`, region)
- mark Q-point บนกราฟและบันทึกเป็น PNG

## ข้อกำหนดระบบ

- Python 3.10 ขึ้นไป
- matplotlib (ตัวเดียวที่เพิ่มจาก standard library)
- ระบบหน่วยที่ใช้ตลอดโปรเจกต์: **mA, kΩ, V** (`V = mA × kΩ`)

## ติดตั้ง

```bash
python -m pip install matplotlib
```

## วิธีรัน

รันจากโฟลเดอร์รากของ repository:

```bash
# เคสปกติ: VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V
python -m src.cli --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1 --out outputs/transfer_curve.png
```

ผลลัพธ์จริง:

```text
N-channel JFET self-bias Q-point
IDSS = 8.000 mA    VP = -4.000 V
VDD  = 15.000 V     RD = 2.000 kOhm     RS = 1.000 kOhm

Q-point
  IDQ  = 2.000 mA   (25.0 % of IDSS)
  VGSQ = -2.000 V
  VDSQ = 9.000 V
  VG   = 0.000 V
  VS   = 2.000 V
  VD   = 11.000 V

Model check
  VGS - VP   = 2.000 V
  VDS margin = 7.000 V   (VDSQ - (VGSQ - VP))
  Saturation = PASS

Small-signal / power
  gm0 = 4.000 mS   (2*IDSS/|VP|)
  gm  = 2.000 mS
  PD  = 18.000 mW

Region: SATURATION
Transfer points: 101
saved: outputs\transfer_curve.png
```

```bash
# เคสที่แบบจำลองไม่ครอบคลุม: ลด VDD เหลือ 6 V
python -m src.cli --idss 8 --vp -4 --vdd 6 --rd 2 --rs 1 --out outputs/transfer_curve_vdd6.png
```

ผลลัพธ์จริง (สรุป): `VDSQ = 0.000 V`, `VDS margin = -2.000 V`, `Saturation = FAIL`,
`Region: WARNING: MODEL_NOT_APPLICABLE`, `PD = 0.000 mW`
พร้อมข้อความเตือนว่า `VDSQ` ต่ำกว่า `VGS - VP` จึงไม่อยู่ใน saturation

```bash
# เคสอินพุตผิด
python -m src.cli --idss 8 --vp 1
# ERROR: VP must be < 0 V for an N-channel JFET, got 1.0

python -m src.cli --idss 0 --vp -4
# ERROR: IDSS must be > 0 mA, got 0.0
```

ค่าเริ่มต้นถ้าไม่ใส่อาร์กิวเมนต์: `--idss 8 --vp -4 --vdd 15 --rd 2 --rs 1 --n 101`
กราฟจะถูกบันทึกที่ `outputs/transfer_curve.png` (สร้างโฟลเดอร์ให้อัตโนมัติ)

## โครงสร้างโปรเจกต์

```text
jfet-analyzer/
├── src/
│   ├── jfet_model.py   # Shockley transfer model (pure)
│   ├── self_bias.py    # Q-point solver + region check (pure)
│   ├── report.py       # จัดข้อความรายงาน (pure)
│   ├── plot.py         # วาด/บันทึกกราฟ (I/O)
│   └── cli.py          # parse input + เรียกโมดูล + print
├── tests/
│   ├── test_jfet_model.py
│   └── test_self_bias.py
├── docs/
│   ├── ideas.md        # ไอเดียก่อนใช้ AI + AI review
│   ├── design.md       # requirements, I/O contract, design decisions
│   ├── validation.md   # 6 test cases พร้อม hand calculation
│   └── data-flow-diagram.png
├── outputs/
│   ├── transfer_curve.png
│   └── transfer_curve_vdd6.png
└── README.md
```

## ทดสอบ

```bash
python -m tests.test_jfet_model
python -m tests.test_self_bias
python -m tests.test_input_contract
```

ทั้งสองคำสั่งควรพิมพ์ `PASS`

## แบบจำลองและข้อจำกัด

- ใช้สมการ Shockley: `ID = IDSS (1 - VGS/VP)^2` เฉพาะช่วง `VP <= VGS <= 0`
  โดย `VP < 0` สำหรับ N-channel
- `VGS <= VP` ถือเป็น cutoff (`ID = 0`); `VGS > 0` ถูกปฏิเสธ (นอกขอบเขต Lab นี้)
- Self-bias ใช้ `VG ≈ 0` (gate ต่อกราวด์ผ่าน `RG`, `IG ≈ 0`) ดังนั้น `VGS = -ID*RS`
- ตรวจ saturation ด้วย `VDS >= VGS - VP`; ถ้าไม่ผ่านจะรายงาน warning
  ไม่ใช่รายงานว่าเป็น Q-point ที่ใช้ได้
- เป็นแบบจำลอง DC อุดมคติ ไม่รวม self-heating, leakage, capacitance,
  ความถี่สูง, noise หรือการกระจายตัวของอุปกรณ์จริง
- ผลลัพธ์ไม่ใช่การรับประกันความปลอดภัยของฮาร์ดแวร์จริง

## เอกสารประกอบ

- Design และ acceptance criteria: [`docs/design.md`](docs/design.md)
- ผลตรวจสอบเทียบการคำนวณมือ: [`docs/validation.md`](docs/validation.md)
