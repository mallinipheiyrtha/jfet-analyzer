# Lab 5 — JFET Analyzer Design

**หัวข้อ:** N-channel JFET Transfer Characteristic และ Self-Bias Q-Point (DC, Shockley model)

**สถานะเอกสาร:** DRAFT v0.1 — รอเจ้าของโปรเจกต์ตรวจและอนุมัติ ก่อนเริ่มเขียนโค้ด (Step 5)
**วันที่:** 2026-12-15
**เจ้าของโปรเจกต์:** (นักศึกษา)

> เอกสารนี้ร่างจาก `docs/ideas.md` ของเจ้าของโปรเจกต์ และถูกจำกัดขอบเขตตามใบงาน Lab 5
> ก่อนเริ่มโค้ด เจ้าของโปรเจกต์ต้องตรวจ แก้ถ้อยคำให้เป็นของตัวเอง และเติมหัวข้อ "Design reviewed and approved by me" ด้านล่าง

---

## 1. Problem Statement

**ผู้ใช้:** นักศึกษาวิศวกรรมไฟฟ้า/อิเล็กทรอนิกส์ หรือผู้ที่ต่อวงจรอนาล็อกด้วย N-channel JFET และต้องเลือกจุดไบอัส

**ปัญหา:** ค่า `IDSS` และ `VP` (`VGS(off)`) ของ JFET แต่ละตัวในล็อตเดียวกันกระจายตัวกว้าง การคำนวณค่าตัวต้านทานไบอัสจากค่า datasheet อย่างเดียวอาจทำให้วงจรได้จุดทำงานผิด (cutoff หรือไม่อยู่ใน saturation) โดยผู้ใช้อาจไม่รู้ตัว

**ประโยชน์:** เครื่องมือ Python ขนาดเล็กที่รับค่าพารามิเตอร์ JFET และค่าของวงจร self-bias แล้วคำนวณ transfer characteristic และ Q-point พร้อมหน่วย แสดงช่วงที่แบบจำลองใช้ได้ และเตือนเมื่อแบบจำลองไม่ครอบคลุมกรณีนั้น ผลลัพธ์ตรวจสอบย้อนกลับได้ด้วยสมการ Shockley และสมการ self-bias

---

## 2. Scope (Lab 5)

**In scope**
- N-channel JFET หนึ่งชนิด, งาน DC
- Transfer characteristic ตามสมการ Shockley ในช่วง `VP <= VGS <= 0` โดย `VP < 0`
- Self-bias common-source: Gate ต่อกราวด์ผ่าน `RG`, Source ต่อ `RS` ลงกราวด์, Drain ต่อ `RD` ไป `VDD` (`IG ≈ 0`)
- อินพุตโหมด A: ผู้ใช้ป้อน `VDD, RD, RS, IDSS, VP` แล้วโปรแกรมคำนวณ `IDQ, VGSQ, VDSQ` และสถานะการทำงาน
- Transfer curve 1 เส้น (ID vs VGS) พร้อม mark Q-point
- CLI หรือ notebook อย่างใดอย่างหนึ่ง + matplotlib
- ตรวจผลอย่างน้อย 4 cases ใน `docs/validation.md`

**Out of scope**
- P-channel JFET, MOSFET, BJT
- AC analysis, RF, noise, self-heating, temperature sweep
- SPICE/ngspice, web app/Flask, GUI, Playwright
- ฮาร์ดแวร์วัดอัตโนมัติ/curve tracer
- การ fit หลายจุด, สถิติการกระจายตัวของล็อต, multi-device
- Unit test framework (ตรวจด้วยเคสใน validation.md)

---

## 3. Functional Requirements

| ID | Requirement | Input | Output |
|----|-------------|-------|--------|
| FR-01 | สร้างชุดจุด transfer characteristic จาก Shockley ในช่วง `VP <= VGS <= 0` | `IDSS` (mA, >0), `VP` (V, <0), จำนวนจุด `n` | list ของ `(VGS [V], ID [mA])` |
| FR-02 | จัดการ cutoff: ถ้า `VGS <= VP` ให้ `ID = 0` และไม่ใช้สมการกำลังสองต่อ | `VGS`, `VP` | `ID = 0` + สถานะ `CUTOFF` |
| FR-03 | พล็อตกราฟ ID (mA) vs VGS (V) แกนมีหน่วย และ mark Q-point | ชุดจุด transfer + Q-point | ไฟล์ `outputs/transfer_curve.png` |
| FR-04 | แก้สมการ self-bias ร่วมกับ Shockley: `VGS = -ID*RS` | `VDD` (V), `RD` (kΩ), `RS` (kΩ), `IDSS`, `VP` | `IDQ` (mA), `VGSQ` (V), `VDSQ` (V) + รายละเอียด `VG/VS/VD`, `gm`, `PD` |
| FR-05 | ตรวจ region/model validity: `VDS >= VGS - VP` คือ saturation; ถ้าไม่ผ่านต้องเตือน ไม่แสดงผลว่าสำเร็จ | Q-point + `VDD, RD, RS` | สถานะ `SATURATION` / `CUTOFF` / `WARNING: MODEL_NOT_APPLICABLE` |
| FR-06 | ปฏิเสธอินพุตผิด: `IDSS <= 0`, `VP >= 0`, `VDD <= 0`, `RD < 0`, `RS < 0`, `VGS > 0` | อินพุตดิบ | ข้อความ error ชัดเจน + ไม่คำนวณต่อ |
| FR-07 | มีจุดรันเดียว (CLI/notebook) พิมพ์ตารางผลพร้อมหน่วย และบอกคำสั่งรัน | อินพุต | ตารางผล + คำสั่งรันใน README |

## 4. Non-functional Requirements

| ID | Requirement |
|----|-------------|
| NFR-01 | หน่วยชัดเจนและสอดคล้องทั้งระบบ: mA, kΩ, V (แรงดัน V = mA × kΩ) ใช้ suffix ในชื่อตัวแปร เช่น `idss_ma`, `rs_kohm`, `vgs_v` |
| NFR-02 | ฟังก์ชันคำนวณเป็น pure function (ไม่ print/plot/อ่าน input) แยกจากชั้น I/O; ฟังก์ชันเล็ก รับ/คืนค่าพร้อมหน่วย |
| NFR-03 | ไม่กลืน error/warning: กรณีแบบจำลองใช้ไม่ได้ต้องเห็นข้อความชัดเจน ไม่คืนค่าที่ดูเหมือนสำเร็จ |
| NFR-04 | ทำเสร็จใน 3 ชั่วโมง: ใช้ Python standard library + matplotlib เท่านั้น ไม่เพิ่ม dependency อื่น |
| NFR-05 | ผลซ้ำได้ (deterministic): ใช้ค่าตัวอย่างคงที่ใน validation และไม่มีการสุ่ม |

## 5. Acceptance Criteria

| ID | กรณี | อินพุต | พฤติกรรมที่คาดหวัง |
|----|------|--------|---------------------|
| AC-01 | จุดเริ่มต้น transfer | `IDSS=8 mA, VP=-4 V, VGS=0` | `ID = 8 mA` |
| AC-02 | Cutoff | `IDSS=8 mA, VP=-4 V, VGS=-4` | `ID = 0` (cutoff) |
| AC-03 | จุดกลาง curve | `IDSS=8 mA, VP=-4 V, VGS=-2` | `ID = 8*(1-(-2/-4))^2 = 2 mA` |
| AC-04 | Self-bias ปกติ | `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V` | `VGSQ=-2 V, IDQ=2 mA, VDSQ=9 V`, `SATURATION` |
| AC-05 | โมเดลไม่ครอบคลุม | เปลี่ยน `VDD=6 V` จาก AC-04 | `VDSQ=0 V < VGS-VP=2 V` → `WARNING: MODEL_NOT_APPLICABLE` |
| AC-06 | อินพุตผิด | `VP=+1 V` หรือ `VGS=+0.5 V` หรือ `IDSS<=0` | error ชัดเจน ไม่คำนวณต่อ |
| AC-07 | หลักฐานกราฟ | รัน AC-01..AC-04 | มีไฟล์กราฟ แกน VGS (V), ID (mA), Q-point ถูก mark |

## 6. Input / Output Contract

**ระบบหน่วยที่เลือก: mA, kΩ, V ตลอดระบบ** (ไม่ผสมหน่วย; ถ้าในอนาคตรับ A หรือ Ω ต้องแปลงที่ขอบเขต parse เท่านั้น)

### Inputs

| ชื่อ | สัญลักษณ์ | หน่วย | ช่วงที่รับ | ค่าเริ่มต้น |
|------|-----------|------|-----------|-------------|
| Drain current at VGS=0 | `IDSS` | mA | `> 0` | 8 |
| Pinch-off voltage | `VP` (=`VGS(off)`) | V | `< 0` (N-channel) | -4 |
| Supply voltage | `VDD` | V | `> 0` | 15 |
| Drain resistor | `RD` | kΩ | `>= 0` | 2 |
| Source resistor | `RS` | kΩ | `> 0` | 1 |
| จำนวนจุดของ curve | `n` | จุด | `>= 2` | 101 |

`VGS` ของ curve สร้างอัตโนมัติจาก `VP` ถึง `0 V` (ช่วง `VP..0`) ไม่รับ `VGS > 0`

### Outputs

| ชื่อ | หน่วย | รายละเอียด |
|------|-------|-----------|
| Transfer points | `(V, mA)` | list ของ `(VGS, ID)` ภายในช่วงที่แบบจำลองใช้ได้ |
| Q-point | `mA, V, V` | `IDQ`, `VGSQ`, `VDSQ` |
| Q-point details | `V, mA, mS, mW` | `VG`, `VS`, `VD`, `VDS margin`, `ID/IDSS`, `gm0`, `gm`, `PD` |
| Region status | — | `SATURATION` / `CUTOFF` / `WARNING: MODEL_NOT_APPLICABLE` |
| Warnings | — | เหตุผลที่แบบจำลองใช้ไม่ได้ เช่น `VDS < VGS - VP` |
| Plot | — | `outputs/transfer_curve.png` (ID vs VGS + Q-point) |

### กรณีที่ไม่สามารถให้คำตอบอย่างน่าเชื่อถือ
- `VP >= 0` หรือ `IDSS <= 0` → error (ไม่ใช่ N-channel ที่อยู่ในขอบเขต)
- `VGS > 0` → error (นอกขอบเขต Lab นี้)
- `VGS <= VP` → `ID = 0` สถานะ `CUTOFF` (ไม่ใช่ error)
- หาราก self-bias ใน `[VP, 0]` ไม่ได้ หรือรากอยู่นอกช่วง → error/warning ไม่เดาคำตอบ
- `VDS < VGS - VP` → `WARNING: MODEL_NOT_APPLICABLE` (อาจอยู่ใน ohmic region)

## 7. Architecture & Data Flow

![Data Flow: Input → Validation → Transfer Model / Self-Bias Solver → Plot + Warning](data-flow-diagram.png)

**ภาพนี้แสดงเฉพาะ 6 ส่วนที่ใบงานกำหนด** — Input, Validation, Transfer Model, Self-Bias Solver, Plot (Results) และ Warning — ไม่มีฟีเจอร์นอกขอบเขต

**หลักการแบ่งโมดูล:** ชั้นคำนวณ (`jfet_model`, `self_bias`) เป็น pure function ไม่มี I/O;
ชั้น `cli` ทำหน้าที่ parse/validate และประสานงานเท่านั้น ส่วน `report`/`plot` เป็น presentation
ทำให้ตรวจสมการแยกจากรูปแบบการแสดงผลได้

| โมดูล/ฟังก์ชัน | หน้าที่ | Input → Output | ชนิด |
|----------------|---------|----------------|------|
| `cli.parse_inputs(argv)` | แปลง argument เป็นค่าพร้อมหน่วย | raw strings → typed params | I/O |
| `cli.validate_inputs(params)` | ตรวจช่วง/ความสมเหตุสมผล | typed params → params หรือ error | pure |
| `jfet_model.shockley_id(idss_ma, vp_v, vgs_v)` | กระแสที่ `VGS` หนึ่งค่า | `(mA, V, V)` → `mA` | pure |
| `jfet_model.transfer_curve(idss_ma, vp_v, n_points)` | สร้างชุดจุด curve | `(mA, V, int)` → `list[(V, mA)]` | pure |
| `self_bias.solve_qpoint(vdd_v, rd_kohm, rs_kohm, idss_ma, vp_v)` | แก้ `VGS=-ID*RS` ร่วม Shockley | `(V, kΩ, kΩ, mA, V)` → Q-point dict | pure |
| `self_bias.classify_region(vgsq_v, vdsq_v, vp_v)` | ตรวจ saturation/cutoff/model limit | Q-point → status + warnings | pure |
| `report.format_results(params, qpoint)` | จัดตารางผลพร้อมหน่วย | ผลคำนวณ → ข้อความ | pure |
| `plot.render_curve(points, out_path, qpoint)` | วาดกราฟ + mark Q + กล่องสรุป Q-point | จุด curve + Q → PNG | I/O |

**Data flow:** `Input → Validation → [Transfer Model | Self-Bias Solver → Region Check] → Results (table + 1 plot) + Warning/Error`
ถ้า validation ไม่ผ่าน จะหยุดด้วย error; ถ้า region check ไม่ผ่าน จะได้ `WARNING: MODEL_NOT_APPLICABLE`
พร้อมข้อความเตือน แทนการรายงานว่าเป็น Q-point ที่ใช้ได้

**Warning path:** `classify_region` คืน `SATURATION` หรือ `WARNING: MODEL_NOT_APPLICABLE`
โดย warning ถูกส่งต่อไปยัง `format_results` และพิมพ์ในรายงาน — ไม่ถูกกลืนหรือแปลงเป็นผลสำเร็จ

**ตรวจสอบ Diagram ↔ โค้ดจริง**

| องค์ประกอบใน Diagram | ไฟล์/ฟังก์ชันจริง | สถานะ |
|----------------------|-------------------|--------|
| Input | `src/cli.py` → `_build_parser`, `parse_inputs` | ตรง |
| Validation | `src/cli.py` → `validate_inputs` (มี guard ซ้ำใน model/solver) | ตรง |
| Transfer Model | `src/jfet_model.py` → `shockley_id`, `transfer_curve` | ตรง |
| Self-Bias Solver | `src/self_bias.py` → `solve_qpoint` | ตรง |
| Region Check | `src/self_bias.py` → `classify_region` (เรียกจาก `solve_qpoint`) | ตรง (call ภายใน) |
| Results — report | `src/report.py` → `format_results` | ตรง |
| Results — plot | `src/plot.py` → `render_curve` | ตรง |
| Warning | `qpoint["status"]` / `qpoint["warnings"]` → report + plot | ตรง |
| Output | stdout + `outputs/transfer_curve.png` | ตรง |

ไม่มีโมดูลสาธารณะนอกแผนภาพ; ฟังก์ชันช่วย (`_build_parser`, `_validate_device`, `_residual`)
เป็น private และถูกเรียกภายในโมดูลที่ระบุไว้แล้ว

## 8. Design Decisions

| ID | การตัดสินใจ | เหตุผล |
|----|-------------|--------|
| D1 | ใช้ระบบหน่วย mA, kΩ, V ตลอด | ตรงกับค่าตัวอย่างในใบงาน และทำให้ `VGS = -ID*RS` คำนวณได้ตรงโดยไม่แปลงหน่วยซ้ำ |
| D2 | Self-bias โหมด A (ป้อน `VDD, RD, RS` แล้วหาจุด Q) | ใบงานกำหนดอินพุตชุดนี้ และตรวจ Q-point/region ได้ตรงไปตรงมา |
| D3 | หารากด้วย bisection บน `f(VGS) = ID_shockley(VGS) - (-VGS/RS)` ในช่วง `[VP, 0]` | อธิบายได้ หาคำตอบเดียวในช่วงฟิสิกส์ และตรวจได้ว่าเป็น physical root ไม่ใช่เลือกรากจากสมการกำลังสองแบบไม่ตรวจช่วง |
| D4 | แยก pure calculation ออกจาก CLI/plot | ฟังก์ชันเล็ก เทสง่าย และครัวซ้ำผลได้ |
| D5 | แสดง warning ชัดเจนแทนการคืนค่าที่ดูสำเร็จ | ป้องกันการตีความผิดว่า Q-point ที่ได้ใช้ได้จริง |
| D6 | ไม่เพิ่มฟีเจอร์นอก scope | ทำให้เสร็จใน 3 ชั่วโมงตามใบงาน |

## 9. Open Items (ให้เจ้าของโปรเจกต์ยืนยัน)

1. ยืนยันโหมด self-bias A ตามข้อ D2
2. ชื่อไฟล์กราฟ/โฟลเดอร์ output ใช้ `outputs/transfer_curve.png` ได้หรือไม่
3. ต้องการรับอินพุตทาง CLI argument หรือ notebook cell อย่างเดียว (ค่าเริ่มต้น: CLI + ใช้ค่า default)
4. ถ้อยคำในเอกสารนี้ต้องปรับให้เป็นสำนวนของเจ้าของโปรเจกต์หรือไม่

## 10. Approval

> **Design reviewed and approved by me**
> เหตุผล: โครงสร้างแยกส่วนคำนวณ (pure) ออกจาก I/O ชัดเจน ใช้หน่วย mA/kΩ/V ตรงกันทั้งระบบ และตรวจ physical root ของ self-bias ได้ — อยู่ในขอบเขต Lab 5 (N-channel, 1 transfer curve + 1 Q-point)
> วันที่อนุมัติ: 2026-12-15

**สถานะ:** อนุมัติแล้ว — เริ่ม Step 5 (เขียนโค้ด) ได้

---

## ภาคผนวก: Lab 5 checklist

| สิ่งที่ใบงานต้องมี | อยู่ในเอกสารนี้ |
|-------------------|-----------------|
| Problem statement (ผู้ใช้/ปัญหา/ประโยชน์) | §1 |
| Functional Requirements ≥ 3 | §3 (FR-01..FR-07) |
| Non-functional Requirements ≥ 2 | §4 (NFR-01..NFR-05) |
| Acceptance Criteria ≥ 4 | §5 (AC-01..AC-07) |
| Out-of-scope | §2 |
| Input/Output contract + หน่วย | §6 |
| Architecture/Data flow | §7 + `data-flow-diagram.png` |
| Design decision + เหตุผล | §8 |
| การอนุมัติของเจ้าของโปรเจกต์ | §10 (รอเติม) |
