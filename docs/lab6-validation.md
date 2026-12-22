# Lab 06 — Engineering Validation Evidence

เอกสารนี้สรุปผลตรวจสอบระบบ **FET Bias & Q-Point Analyzer** เทียบกับสมการในใบงาน Lab 06
ค่าเริ่มต้นทั้งหมดเป็นหน่วย **V, kΩ, mA** และ e-MOSFET ใช้ `K` หน่วย **mA/V²**
ผลทั้งหมดสร้างจาก `src.analyzer.analyze_case` (pure Python) และถูกตรวจซ้ำด้วย
`tests/test_lab6_analyzer.py` รวมถึงทดสอบผ่าน HTTP API/Web UI

## 1. Coverage — EE01–EE09

| Case | FET | Bias Method | IDQ (mA) | VGSQ (V) | VDSQ (V) | VG (V) | VS (V) | VD (V) | Status |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| EE01 | JFET | Fixed Bias | 2.000 | -2.000 | 11.000 | -2.000 | 0.000 | 11.000 | SATURATION |
| EE02 | JFET | Self-Bias | 2.000 | -2.000 | 9.000 | 0.000 | 2.000 | 11.000 | SATURATION |
| EE03 | JFET | Voltage-Divider Bias | 4.127 | -1.127 | 6.746 | 3.000 | 4.127 | 10.873 | SATURATION |
| EE04 | d-MOSFET | Fixed Bias | 12.500 | 1.000 | 8.750 | 1.000 | 0.000 | 8.750 | SATURATION |
| EE05 | d-MOSFET | Self-Bias | 2.000 | -2.000 | 9.000 | 0.000 | 2.000 | 11.000 | SATURATION |
| EE06 | d-MOSFET | Voltage-Divider Bias | 11.266 | 0.747 | 7.114 | 3.000 | 2.253 | 9.367 | SATURATION |
| EE07 | e-MOSFET | Fixed Bias | 4.000 | 4.000 | 7.000 | 4.000 | 0.000 | 7.000 | SATURATION |
| EE08 | e-MOSFET | Voltage-Divider Bias | 2.000 | 4.000 | 10.000 | 5.000 | 1.000 | 11.000 | SATURATION |
| EE09 | e-MOSFET | Drain-to-Gate Feedback | 4.000 | 4.000 | 4.000 | 4.000 | 0.000 | 4.000 | SATURATION |

หมายเหตุ: ค่าในหนังสือ/ใบงานบางจุดปัดเศษต่างกันเล็กน้อย เช่น EE03 `VGSQ = -1.127 V`,
EE06 `VGSQ = +0.747 V` ซึ่งเป็น physical root ที่เลือกจากช่วงของอุปกรณ์

## 2. Equation Consistency — อย่างน้อย 3 ตัวอย่างครบ 3 ตระกูล

### ตัวอย่าง A — EE02 JFET Self-Bias (Shockley)

`IDSS = 8 mA`, `VP = -4 V`, `VDD = 15 V`, `RD = 2 kΩ`, `RS = 1 kΩ`, `RG = 1000 kΩ`

- Bias relation: `VG = 0 V` (Gate ต่อ Ground ผ่าน RG, `IG ≈ 0`), `VGS = -ID·RS`
- Device model: `ID = IDSS(1 - VGS/VP)²`
- แทนค่า: `2.000 = 8.000(1 - (-2.000)/(-4.000))²`
- Node voltages: `VS = IDQ·RS = 2.000·1 = 2.000 V`,
  `VD = VDD - IDQ·RD = 15.000 - 2.000·2 = 11.000 V`,
  `VDSQ = VD - VS = 9.000 V`
- Region check: `VDSQ = 9.000 V ≥ VGSQ - VP = -2.000 - (-4.000) = 2.000 V` → `SATURATION`
- ตรวจกราฟ: Transfer Curve (`Shockley`) ตัด Self-Bias Line ที่ `(-2 V, 2 mA)`;
  Q อยู่บน Drain Load Line `VDS = 15 - 3·ID` ที่ `(9 V, 2 mA)`

### ตัวอย่าง B — EE04 d-MOSFET Fixed Bias (Shockley ที่ VGS บวก)

`IDSS = 8 mA`, `VP = -4 V`, `VDD = 15 V`, `RD = 0.5 kΩ`, `RS = 0`, `VG = +1 V`

- Bias relation: `VGS = VG = +1.000 V` (Source grounded)
- Device model: `ID = 8.000(1 - (1.000)/(-4.000))² = 8.000(1.250)² = 12.500 mA`
- Node voltages: `VS = 0.000 V`, `VD = 15.000 - 12.500·0.5 = 8.750 V`, `VDSQ = 8.750 V`
- Region check: `VGSQ - VP = 1.000 - (-4.000) = 5.000 V`;
  `VDSQ = 8.750 V ≥ 5.000 V` → `SATURATION`
- สื่อความหมาย: d-MOSFET ทำงานได้ที่ `VGS > 0` ต่างจาก JFET ที่モデลนี้ห้าม `VGS > 0`

### ตัวอย่าง C — EE07 e-MOSFET Fixed Bias (Square-law + Threshold)

`VT = 2 V`, `K = 1 mA/V²`, `VDD = 15 V`, `RD = 2 kΩ`, `RS = 0`, `VG = +4 V`

- Bias relation: `VGS = VG = +4.000 V`
- Device model: `ID = K(VGS - VT)² = 1.000(4.000 - 2.000)² = 4.000 mA`
- Node voltages: `VS = 0.000 V`, `VD = 15.000 - 4.000·2 = 7.000 V`, `VDSQ = 7.000 V`
- Region check: `VGSQ - VT = 4.000 - 2.000 = 2.000 V`;
  `VDSQ = 7.000 V ≥ 2.000 V` → `SATURATION`
- กราฟใช้ Square-law Transfer Curve ไม่ใช้ Shockley และ Bias Line เป็นเส้นแนวตั้ง `VGS = 4 V`

### ตัวอย่าง D — EE09 e-MOSFET Drain-to-Gate Feedback

`VT = 2 V`, `K = 1 mA/V²`, `VDD = 12 V`, `RD = 2 kΩ`, `RG = 1000 kΩ`

- Bias relation: Gate ต่อ Drain ผ่าน `RG` และ `IG ≈ 0` จึงได้
  `VG = VD = VDD - ID·RD` และ `VGS = VG`
- Equation: `VGS = 12 - 2·ID` และ `ID = 1·(VGS - 2)²`
- Physical root: `VGSQ = 4.000 V` (อีกราก `-0.5 V` อยู่ใต้ `VT` จึงใช้ไม่ได้)
- `IDQ = (4.000 - 2.000)² = 4.000 mA`; `VG = VD = 12 - 4·2 = 4.000 V`; `VDSQ = 4.000 V`
- `VDSQ = 4.000 V ≥ VGSQ - VT = 2.000 V` → `SATURATION`

### ตัวอย่าง EE03 — เลือก Physical Root

`VDD = 15 V`, `RD = 1 kΩ`, `RS = 1 kΩ`, `R1 = 400 kΩ`, `R2 = 100 kΩ`, `IDSS = 8 mA`, `VP = -4 V`

- `VG = 15·100/(400+100) = 3.000 V` (ไม่เท่ากับ `VGSQ`)
- `VGS = 3 - ID·1` และ `ID = 8(1 - VGS/(-4))²`
- รากทางคณิตศาสตร์: `VGS ≈ -1.127 V` และ `≈ -8.873 V`; เลือกเฉพาะรากในช่วง `VP <= VGS <= 0`
  ได้ `VGSQ = -1.127 V`, `IDQ = 4.127 mA`, `VDSQ = 6.746 V`

## 3. Sensitivity — เปลี่ยนพารามิเตอร์แล้ว Q/กราฟเปลี่ยน

| การทดลอง | ก่อนเปลี่ยน | หลังเปลี่ยน | ข้อสรุปทางวิศวกรรม |
|---|---|---|---|
| EE02 เพิ่ม `RS` 1 → 2 kΩ | `IDQ=2.000 mA, VGSQ=-2.000 V, VDSQ=9.000 V` | `IDQ=1.219 mA, VGSQ=-2.438 V, VDSQ=10.123 V` | `RS` มากขึ้นทำให้เส้น Self-Bias ชันขึ้น (`VGS=-ID·RS`) จุดตัดเลื่อนไปทาง `VGS` ลบมากขึ้นและ `ID` ลดลง |
| EE07 เพิ่ม `VT` 2 → 3 V | `IDQ=4.000 mA, VDSQ=7.000 V` | `IDQ=1.000 mA, VDSQ=13.000 V` | `VT` สูงขึ้นทำให้ `(VGS-VT)` ลดลงตาม Square-law กระแสลดลงและแรงดันตกคร่อม `RD` น้อยลง |
| EE09 เปลี่ยน `RG` 1000 → 10000 kΩ | `IDQ=4.000 mA, VGSQ=4.000 V` | `IDQ=4.000 mA, VGSQ=4.000 V` | ในอุดมคติ DC `IG ≈ 0` จึงไม่มีแรงดันตกคร่อม `RG` และ `RG` ไม่เปลี่ยน Q |

## 4. Model Limits / Warning / Cutoff / Invalid

| กรณีทดสอบ | ผลลัพธ์ | เหตุผล |
|---|---|---|
| EE07 ลด `VG` 4 → 1 V (`< VT = 2 V`) | `CUTOFF`, `IDQ=0 mA, VGSQ=1 V, VDSQ=15 V` | e-MOSFET ไม่นำกระแสเมื่อ `VGS <= VT`; รายงาน Cutoff ไม่ใช้สมการ Square-law |
| EE02 ลด `VDD` 15 → 7 V | `WARNING: MODEL_NOT_APPLICABLE`, `IDQ=2 mA, VGSQ=-2 V, VDSQ=1 V`, margin `-1 V` | `VDSQ=1 V < VGSQ-VP=2 V` จึงไม่อยู่ใน Saturation; แสดง candidate พร้อมเตือน ไม่ยืนยันว่าใช้ได้ |
| EE01 ตั้ง `VG` = +1 V | `INVALID: INPUT`, ไม่มี Q-point | JFET N-channel ถูก forward bias (`VGS > 0`) นอกแบบจำลอง Shockley `VP <= VGS <= 0` |
| EE03 ลด `RS` 1 → 0.2 kΩ | `WARNING: NO_PHYSICAL_ROOT`, ไม่มี Q-point | เส้น Bias Line ไม่ตัด Shockley Curve ในช่วง `VP <= VGS <= 0` (ต้องใช้รากที่อยู่นอกขอบเขต JFET) |

## 5. Graph Consistency

- `graphs.transfer.qpoint` เท่ากับ `[VGSQ, IDQ]` จากผลคำนวณจริงทุกกรณี
- `graphs.load.qpoint` เท่ากับ `[VDSQ, IDQ]` และ Q อยู่บนสมการ
  `VDS = VDD - ID·(RD + RS)` ภายใน tolerance `1e-6`
- Device curve ใช้สมการตรงชนิด FET: Shockley สำหรับ JFET/d-MOSFET และ Square-law สำหรับ e-MOSFET
- Bias Line ใช้สมการวงจรจริง: Fixed เป็นเส้นแนวตั้ง, Self/Divider มีความชันตาม `RS`,
  Drain Feedback เป็นเส้น `ID = (VDD - VGS)/RD`
- Drain Load Line ใช้แกน `VDS (V) / ID (mA)` แยกจาก Transfer Curve `VGS (V) / ID (mA)`
- กรณี Cutoff แสดง Q ที่ `IDQ = 0 mA` และไม่วาด Q เป็น Saturation

## 6. Schematic & Symbol Consistency (ER-05)

Schematic ใช้สัญลักษณ์ N-channel มาตรฐานและแยกตระกูลอุปกรณ์อย่างชัดเจน:

| อุปกรณ์ | สัญลักษณ์ที่วาด | ขาและโทโพโลยี |
|---|---|---|
| JFET N-channel | เส้น Channel ต่อเนื่อง + ลูกศรที่ Gate ชี้เข้าหา Channel | D ด้านบน, S ด้านล่าง, G ด้านซ้าย |
| d-MOSFET N-channel | Gate plate แยกจาก Channel + Channel เส้นต่อเนื่อง + ลูกศรที่ Body ชี้เข้าหา Channel และต่อไปยัง Source | D ด้านบน, S ด้านล่าง, G ด้านซ้าย |
| e-MOSFET N-channel | Gate plate แยกจาก Channel + Channel เส้นขาด 3 ส่วน + ลูกศรที่ Body ชี้เข้าหา Channel และต่อไปยัง Source | D ด้านบน, S ด้านล่าง, G ด้านซ้าย |

การต่อวงจรตรงกับสมการของแต่ละกรณี:

- **Fixed Bias (EE01, EE04, EE07):** VG source ต่อระหว่าง Gate กับ Ground, Source ต่อ Ground, RD จาก VDD ไป Drain
- **Self-Bias (EE02, EE05):** RG จาก Gate ไป Ground, RS จาก Source ไป Ground, RD จาก VDD ไป Drain
- **Voltage-Divider (EE03, EE06, EE08):** R1 จาก VDD ไป Gate node, R2 จาก Gate node ไป Ground, RS จาก Source ไป Ground, RD จาก VDD ไป Drain (มี junction dot ที่ Gate node)
- **Drain-to-Gate Feedback (EE09):** RG ต่อจาก Drain node กลับไป Gate, Source ต่อ Ground (RS = 0), RD จาก VDD ไป Drain node (มี junction dot ที่ Drain node)

ตรวจผ่าน Chromium แล้วว่าทั้ง 3 ตระกูลแสดงสัญลักษณ์ต่างกันจริง, ค่าอุปกรณ์ที่แสดงตรงกับ input ปัจจุบัน,
และไม่มี JavaScript error

## 7. Automated Verification

```bash
python -m unittest tests.test_lab6_analyzer -v
# Ran 30 tests ... OK

python -m tests.test_jfet_model     # test_jfet_model: PASS (Lab 5 regression)
python -m tests.test_self_bias      # test_self_bias: PASS (Lab 5 regression)
python -m tests.test_input_contract # test_input_contract: PASS (Lab 5 regression)
```

Web UI ถูกตรวจผ่าน Chromium ใน OpenCode: เลือก EE01–EE09 ครบทั้ง 9 กรณี,
แสดง Q-point/สถานะ/สมการ/กราฟทั้งสอง, ปรับ `RS`, `VDD`, `VG`, `VT`, `RG` แล้วผลอัปเดต,
และแสดง Warning/Cutoff/Invalid ตามเงื่อนไขโดยไม่มี JavaScript error
