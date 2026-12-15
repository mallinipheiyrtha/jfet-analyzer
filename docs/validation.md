# Validation — Lab 5 JFET Analyzer

**วันที่:** 2026-12-15
**วิธีรัน:**

```bash
python -m src.cli --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1 --out outputs/transfer_curve.png
python -m src.cli --idss 8 --vp -4 --vdd 6  --rd 2 --rs 1 --out outputs/transfer_curve_vdd6.png
python -m src.cli --idss 8 --vp 1
python -m src.cli --idss 0 --vp -4
```

ระบบหน่วย: กระแส mA, ความต้านทาน kΩ, แรงดัน V

## ผลการทดสอบ

| Case | Input / เงื่อนไข | Expected | Observed (จากโปรแกรม) | PASS/FAIL |
|------|------------------|----------|------------------------|-----------|
| J1 | `IDSS=8 mA`, `VP=-4 V`, `VGS=0` | `ID = IDSS = 8 mA` | `ID = 8.000000 mA` | PASS |
| J2 | `IDSS=8 mA`, `VP=-4 V`, `VGS=VP=-4` | `ID = 0` (cutoff) | `ID = 0.000000 mA` | PASS |
| J3 | `IDSS=8 mA`, `VP=-4 V`, `VGS=-2` | `ID = 8(1-(-2/-4))² = 2 mA` | `ID = 2.000000 mA` | PASS |
| J4 | `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V` | `VGSQ=-2 V, IDQ=2 mA, VDSQ=9 V`, SATURATION | `IDQ=2.000 mA (25.0 %)`, `VGSQ=-2.000 V`, `VDSQ=9.000 V`, `VD=11.000 V`, `VS=2.000 V`, `VDS margin=7.000 V`, `gm=2.000 mS`, `PD=18.000 mW`, `SATURATION` | PASS |
| J5 | เปลี่ยนเฉพาะ `VDD=6 V` จาก J4 | `VDSQ=0 V < VGS-VP=2 V` → WARNING | `VDSQ=0.000 V`, `VDS margin=-2.000 V`, `gm=2.000 mS`, `PD=0.000 mW`, `WARNING: MODEL_NOT_APPLICABLE` + ข้อความเตือน | PASS |
| J6 | `VP=+1 V` และ `IDSS=0 mA` | Error ชัดเจน ไม่คำนวณต่อ | `ERROR: VP must be < 0 V for an N-channel JFET, got 1.0` / `ERROR: IDSS must be > 0 mA, got 0.0` | PASS |

## การคำนวณอ้างอิงด้วยมือ

### Transfer (J3)

```
ID = IDSS (1 - VGS/VP)^2
   = 8 mA * (1 - (-2 V)/(-4 V))^2
   = 8 mA * (1 - 0.5)^2
   = 8 mA * 0.25
   = 2 mA
```

### Self-bias (J4)

Gate ต่อกราวด์ผ่าน RG และ `IG ≈ 0` ดังนั้น `VG ≈ 0` และ `VGS = -ID*RS`

ด้วย `RS = 1 kΩ` และ `ID` หน่วย mA: `VGS[V] = -ID[mA]`

```
ID = 8 (1 + VGS/4)^2          (VP = -4 V)
แทน ID = -VGS:
-VGS = 8 (1 + VGS/4)^2
ให้ u = 1 + VGS/4  →  VGS = 4(u-1)
-4(u-1) = 8u^2
8u^2 + 4u - 4 = 0
2u^2 + u - 1 = 0
u = (-1 ± 3)/4  →  u = 0.5 หรือ u = -1
```

- `u = 0.5` → `VGS = -2 V`, `ID = 2 mA` → อยู่ในช่วง `VP <= VGS <= 0` → **ใช้ค่านี้**
- `u = -1` → `VGS = -8 V` → ต่ำกว่า `VP = -4 V` → **ปฏิเสธ** (อยู่นอกช่วงฟิสิกส์)

```
VDS = VDD - ID(RD + RS) = 15 - 2 mA * (2 + 1) kΩ = 15 - 6 = 9 V
Saturation check: VDS >= VGS - VP → 9 V >= -2 - (-4) = 2 V  ✓
```

**การเลือกราก:** โปรแกรมหารากด้วย bisection บน `[VP, 0]` ของ
`f(VGS) = ID_shockley(VGS) - (-VGS/RS)` ซึ่งเป็นฟังก์ชันเพิ่มในช่วงนี้
จึงมีรากเดียวในขอบเขตฟิสิกส์ และไม่มีการเลือกรากที่อยู่นอกช่วง `VP <= VGS <= 0`

### J5 (model limit)

จุดตัด self-bias ไม่ขึ้นกับ `VDD` จึงยังได้ `VGSQ=-2 V, IDQ=2 mA`
แต่ `VDSQ = 6 - 2*(2+1) = 0 V` ซึ่งน้อยกว่า `VGS-VP = 2 V`
แปลว่า JFET ไม่อยู่ใน saturation (อยู่ใน ohmic region) โมเดล Shockley ที่ใช้จึงไม่ครอบคลุมกรณีนี้
โปรแกรมต้องแสดง `WARNING: MODEL_NOT_APPLICABLE` ไม่ใช่รายงานว่า SATURATION — ตรงกับผลที่ได้

### รายละเอียด Q-point ที่โปรแกรมแสดง (J4)

```text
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
```

ความสัมพันธ์ที่ใช้:

- `VG = 0` (gate ต่อกราวด์), `VS = IDQ*RS = 2 mA * 1 kΩ = 2 V`
- `VD = VDD - IDQ*RD = 15 - 2*2 = 11 V`
- `VDSQ = VD - VS = 11 - 2 = 9 V` (ตรงกับ `VDD - IDQ*(RD+RS)`)
- `VDS margin = VDSQ - (VGSQ - VP) = 9 - 2 = 7 V`
- `gm0 = 2*IDSS/|VP| = 2*8/4 = 4 mS`
- `gm = gm0*(1 - VGSQ/VP) = 4*(1 - 0.5) = 2 mS`
- `PD = IDQ*VDSQ = 2 mA * 9 V = 18 mW`

## หมายเหตุ

- ค่าที่บันทึกเป็นผลจากโปรแกรมจริง (stdout) ไม่ได้คัดลอกจากกราฟ
- ความละเอียดของ bisection: หยุดเมื่อช่วงแคบกว่า `1e-12 V` และ normalize `|VDSQ| < 1e-9 V` เป็น `0.0` เพื่อไม่ให้แสดง `-0.000`
- แบบจำลองนี้เป็น DC อุดมคติ ไม่ได้รวม self-heating, leakage, หรือการกระจายตัวของอุปกรณ์จริง
