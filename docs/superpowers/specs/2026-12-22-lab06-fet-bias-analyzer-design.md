# Lab 06 — FET Bias & Q-Point Analyzer Design

**วันที่:** 2026-12-22  
**สถานะ:** อนุมัติแนวทาง A แล้ว (เจ้าของโปรเจกต์สั่งดำเนินการต่อจาก Lab 5 ตามแนวทางที่เสนอ)  
**ต่อเนื่องจาก:** `docs/design.md` (Lab 05 — N-channel JFET Self-Bias CLI)

## 1. Intent และเหตุผล

ต่อยอดโปรเจกต์ `jfet-analyzer` ของ Lab 5 ให้เป็น Web Application สำหรับศึกษา
DC Q-point ของ N-channel FET สามตระกูล (JFET, d-MOSFET, e-MOSFET) ผ่านวงจรไบอัส
ทั้งสี่แบบที่เรียนใน Engineering Electronics ครอบคลุมกรณี EE01–EE09 ตามใบงาน
Lab 06 โดยผู้ใช้เลือกชนิด FET/วงจร ปรับพารามิเตอร์ แล้วเห็นจุด Q สมการที่ใช้
สถานะการทำงาน และกราฟ Transfer/Bias กับ Drain Load Line ที่สอดคล้องกับอินพุตปัจจุบัน

## 2. Goals / Non-goals / Anti-goals

**Goals**
- รองรับ EE01–EE09 ครบ พร้อมค่าเริ่มต้นจากตารางใบงาน
- คำนวณ `IDQ`, `VGSQ`, `VDSQ`, `VG`, `VS`, `VD` และสถานะ `SATURATION`, `CUTOFF`, `WARNING`, `INVALID`
- แสดง Transfer Characteristic + Bias Line และ DC Drain Load Line พร้อม Q-point
- ปรับค่าแล้วผล/กราฟอัปเดตตามอินพุตจริง (ER-01)
- แสดงสมการ การแทนค่า หน่วย และเหตุผลเมื่อแบบจำลองใช้ไม่ได้ (ER-02, ER-03, ER-06)
- Web UI ใช้ได้จริงด้วย Python standard library + browser ปัจจุบัน ไม่เพิ่ม dependency

**Non-goals**
- P-channel, BJT, AC/ความถี่สูง, self-heating, SPICE, ฮาร์ดแวร์วัดจริง
- ระบบ login, ฐานข้อมูล, deployment cloud

**Anti-goals**
- แสดง Q-point เดิมค้างเมื่อเปลี่ยนอินพุต
- ประกาศ `SATURATION` โดยไม่ตรวจ `VDS >= VGS - VP` หรือ `VDS >= VGS - VT`
- ใช้ Shockley กับ e-MOSFET หรือนำ Shockley ไปตัดกับ Drain Load Line บนแกนต่างกัน
- แสดง JFET/d-MOSFET ด้วยสัญลักษณ์เดียวกันจนแยกไม่ออก

## 3. Constraints

- ระบบหน่วยภายใน: **V, kΩ, mA**; e-MOSFET ใช้ `K` หน่วย **mA/V²**
- `VP = VGS(off) < 0` สำหรับ JFET/d-MOSFET N-channel; `IDSS > 0`
- `VT > 0`, `K > 0` สำหรับ enhancement MOSFET
- JFET: `VP <= VGS <= 0`; d-MOSFET: ใช้ Shockley ได้รวม `VGS > 0`; e-MOSFET: `VGS <= VT` เป็น Cutoff
- ห้ามเพิ่ม dependency: ใช้ Python stdlib + matplotlib เฉพาะ CLI เดิม
- คง CLI และเทสต์ Lab 5 เดิมให้ทำงานได้ย้อนหลัง
- โค้ดคำนวณเป็น pure functions แยกจาก HTTP/HTML

## 4. Approaches ที่พิจารณา

| แนวทาง | ข้อดี | ข้อเสีย | สรุป |
|---|---|---|---|
| A. Python core + stdlib HTTP server + vanilla JS/SVG | ใช้สูตร/เทสต์ชุดเดียวกับ CLI; ไม่เพิ่ม dependency; แยก calculation ชัด | เขียน UI/กราฟเองมากกว่า framework | **เลือก** |
| B. Static JavaScript ล้วน | รันง่าย ไม่ต้องมี server | สูตรซ้ำ/ทิ้งโค้ด Python เดิม ตรวจสอบยากกว่า | ไม่เลือก |
| C. Flask/FastAPI + frontend | โครงสร้างคุ้นเคย | เพิ่ม dependency เกินจำเป็น | ไม่เลือก |

## 5. Architecture

```
Browser (HTML/CSS/JS + SVG graphs)
        │ GET / , /api/cases
        │ POST /api/analyze {case, params}
        ▼
src/web.py (stdlib ThreadingHTTPServer, JSON API, static files)
        ▼
src/analyzer.py (pure: solver, node voltages, region status, graph data, equation steps)
        ├── src/fet_model.py (pure: Shockley + e-MOSFET square-law + cutoff)
        └── src/cases.py (metadata 9 กรณี, input schema, defaults, validation ranges)
```

### ไฟล์หลัก

- `src/fet_model.py`: `device_current(family, idss_ma, vp_v, vt_v, k_ma_v2, vgs_v)`,
  `transfer_curve(...)` รองรับ Shockley และ square-law; คืน 0 ที่ cutoff
- `src/cases.py`: `CASE_DEFS` (EE01–EE09), `get_case`, `normalize_params`, `validate_params`
- `src/analyzer.py`: `analyze_case(case_code, raw_params) -> dict`
  - เลือกสมการอุปกรณ์และสมการไบอัสตามกรณี
  - หารากทางฟิสิกส์ด้วย bisection ในช่วงที่สมเหตุสมผล
  - คำนวณ `VG, VS, VD, VDS`, ตรวจ region, สร้าง warning และสถานะ
  - สร้าง `steps` (สมการ/การแทนค่า) และ `graphs` (`transfer`, `load`)
- `src/web.py`: `create_server(host, port)` และ `python -m src.web --port 8000`
- `src/static/index.html`, `styles.css`, `app.js`: UI ภาษาไทย + ศัพท์เทคนิคอังกฤษ,
  parameter inputs ตามกรณี, schematic SVG แยก JFET/MOSFET และ topology, Q cards,
  equation panel, กราฟ SVG สองกราฟ, สถานะ/warning
- `tests/test_lab6_analyzer.py`: unittest ครอบคลุม 9 กรณี, cutoff, warning, invalid,
  no root, sensitivity, graph consistency และ HTTP API

### สมการและการแก้

| กรณี | Device | Bias relation / การแก้ |
|---|---|---|
| EE01 JFET Fixed | Shockley | `VGS = VG`; ถ้า `VG > 0` → INVALID; `VG <= VP` → CUTOFF |
| EE02 JFET Self | Shockley | `VG = 0`, `VGS = -ID*RS`; bisection บน `[VP, 0]` |
| EE03 JFET Divider | Shockley | `VG = VDD*R2/(R1+R2)`, `VGS = VG - ID*RS`; bisection `[VP, 0]` (physical root; VG ไม่เท่ากับ VGS) |
| EE04 d-MOS Fixed | Shockley | `VGS = VG`; รองรับ `VGS > 0`; `VG <= VP` → CUTOFF |
| EE05 d-MOS Self | Shockley | เหมือน EE02 |
| EE06 d-MOS Divider | Shockley | เหมือน EE03 แต่ขยายช่วงถึง `VG` เพื่อรองรับ `VGS > 0` |
| EE07 e-MOS Fixed | `K(VGS-VT)²` | `VGS = VG`; `VG <= VT` → CUTOFF |
| EE08 e-MOS Divider | `K(VGS-VT)²` | `VG = divider`, `VGS = VG - ID*RS`; bisection `[VT, VG]`; `VG <= VT` → CUTOFF |
| EE09 e-MOS Feedback | `K(VGS-VT)²` | `RS = 0`, `VG = VD`, `VGS = VDD - ID*RD`; bisection `[VT, VDD]`; `VDD <= VT` → CUTOFF |

- `VS = ID*RS`, `VD = VDD - ID*RD`, `VDS = VD - VS = VDD - ID*(RD+RS)`
- Shockley region: `VDS >= VGS - VP`; e-MOS region: `VDS >= VGS - VT`
- Region ไม่ผ่าน: ยังแสดง candidate พร้อม `WARNING: MODEL_NOT_APPLICABLE` และ
  `valid_qpoint = false` ไม่รายงานว่า SATURATION
- ไม่มีรากในช่วงฟิสิกส์: `WARNING: NO_PHYSICAL_ROOT`, `qpoint = null`
- ค่าอินพุตผิดรูป/ผิดช่วง: `ValueError` → HTTP 400 + ข้อความชัดเจน

### Graph contract

`graphs.transfer`: `series[]` (device curve + bias line) โดยใช้แกน `VGS (V)` / `ID (mA)`
ร่วมกัน, `qpoint` = `[VGSQ, IDQ]` หรือ null  
`graphs.load`: `series[]` เส้น `VDS = VDD - ID*(RD+RS)` บนแกน `VDS (V)` / `ID (mA)`,
`qpoint` = `[VDSQ, IDQ]` หรือ null  
ทุกกราฟมาจากผลคำนวณชุดเดียวกับ Q-point (ER-04)

### UI flow

1. โหลด `/api/cases` แสดงปุ่ม/ตัวเลือก EE01–EE09
2. เลือกกรณี → แสดง inputs เฉพาะที่เกี่ยวข้องพร้อมหน่วยและค่าเริ่มต้น
3. แก้ค่า → debounce แล้ว `POST /api/analyze` → อัปเดต Q cards, status, equations, graphs, schematic
4. ปุ่ม Reset ค่าเริ่มต้นของกรณีนั้น

## 6. Design Decisions

| ID | Decision | เหตุผล |
|---|---|---|
| L6-D1 | ใช้ pure Python solver + stdlib HTTP server + vanilla JS/SVG | ต่อยอด Lab 5, ไม่เพิ่ม dependency, ทดสอบสมการได้ใน Python |
| L6-D2 | Bisection บนช่วงฟิสิกส์ของ `VGS` | ตรวจ physical root ชัดเจน หลีกเลี่ยงรากนอกช่วง |
| L6-D3 | คง API/CLI Lab 5 เดิม ไม่แก้พฤติกรรม | ไม่ทำ Lab 5 เดิมเสีย |
| L6-D4 | ให้ d-MOSFET ใช้ Shockley ที่ `VGS > 0` ได้ แต่ JFET ไม่ได้ | ตรงหลักอุปกรณ์และใบงาน |
| L6-D5 | `RG` มีในกรณี Self/Feedback แต่เป็น ideal-DC input ที่ไม่เปลี่ยน Q | อธิบาย `IG ≈ 0` ได้ครบตาม ER |
| L6-D6 | คืน candidate Q พร้อม warning เมื่อ region ไม่ผ่าน | ผู้เรียนเห็นความสัมพันธ์และเหตุผล แต่ไม่ยืนยันว่าใช้ได้ |
| L6-D7 | UI ภาษาไทย + สัญลักษณ์/ศัพท์อังกฤษ และ schematic แยก JFET/MOSFET | ตรง ER-05 และช่วยอธิบายผล |

## 7. Acceptance Criteria

- EE01–EE09 ทุกกรณีคืนค่าตรงกับสมการและค่าเริ่มต้นในใบงาน (ทดสอบอัตโนมัติ)
- EE02 `VDD=15, RD=2, RS=1, IDSS=8, VP=-4` → `IDQ=2 mA, VGSQ=-2 V, VDSQ=9 V, SATURATION`
- EE03 เลือกราก physical `VGSQ ≈ -1.127 V` ไม่ใช่รากนอกช่วง
- EE04 ให้ `VGS=+1 V, IDQ=12.5 mA`
- EE07 ลด `VG` ต่ำกว่า `VT` → `CUTOFF`
- EE02 ลด `VDD` จน `VDS < VGS - VP` → `WARNING: MODEL_NOT_APPLICABLE`
- เปลี่ยน `RS`, `VT`, `VDD` แล้ว Q-point/กราฟเปลี่ยนถูกทิศทาง
- กราฟทั้งสองมี Q ตรงกับผลคำนวณ และ Bias Line ตัด Device Curve ที่ Q
- หน้าเว็บใช้งานได้จริงบน `python -m src.web` และ API ตอบ JSON ถูกต้อง

## 8. สิ่งที่ Builder ต้องทำ

- เขียนเทสต์ก่อน implementation ตาม TDD
- สร้าง/แก้ไฟล์ตาม Architecture โดยไม่แตะพฤติกรรม Lab 5 เดิม
- ตรวจ `python -m unittest discover -s tests -p "test_lab6*.py" -v` และเทสต์ Lab 5 เดิม
- อัปเดต README และเพิ่มเอกสารหลักฐานผลกรณี EE01–EE09 / sensitivity / model limits
- commit งานเป็นขั้นตอน
