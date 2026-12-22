/* Lab 06 — FET Bias & Q-Point Analyzer front end (vanilla JS + SVG). */

const state = {
  cases: [],
  byCode: new Map(),
  currentCode: null,
  requestSeq: 0,
  timer: null,
  result: null,
};

const $ = (selector) => document.querySelector(selector);

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[ch]));
}

function fmt(value, digits = 3) {
  const number = Number(value);
  return Number.isFinite(number) ? number.toFixed(digits) : "—";
}

function trimNum(value, digits = 2) {
  const number = Number(value);
  if (!Number.isFinite(number)) return "—";
  const text = number.toFixed(digits);
  return text.includes(".") ? text.replace(/\.?0+$/, "") : text;
}

/* ---------- Math notation helpers ---------- */

const MATH_SYMBOLS = {
  VGSQ: ["V", "GSQ"], VDSQ: ["V", "DSQ"], IDSS: ["I", "DSS"], IDQ: ["I", "DQ"],
  VGS: ["V", "GS"], VDS: ["V", "DS"], VDD: ["V", "DD"],
  VP: ["V", "P"], VT: ["V", "T"], VG: ["V", "G"], VS: ["V", "S"], VD: ["V", "D"],
  RD: ["R", "D"], RS: ["R", "S"], RG: ["R", "G"], R1: ["R", "1"], R2: ["R", "2"],
  ID: ["I", "D"], IG: ["I", "G"], K: ["K", ""],
};
const MATH_TOKEN_RE = /\b(VGSQ|VDSQ|IDSS|IDQ|VDD|VGS|VDS|VP|VT|VG|VS|VD|RD|RS|RG|R1|R2|ID|IG|K)\b/g;

function mathOperators(raw) {
  return esc(String(raw ?? ""))
    .replace(/&lt;=/g, "≤")
    .replace(/&gt;=/g, "≥")
    .replace(/->/g, "→")
    .replace(/ - /g, " − ")
    .replace(/= -/g, "= −")
    .replace(/\(-/g, "(−");
}

function mathHtml(raw) {
  return mathOperators(raw)
    .replace(/\^(\d+)/g, "<sup>$1</sup>")
    .replace(MATH_TOKEN_RE, (token) => {
      const [base, sub] = MATH_SYMBOLS[token];
      return `<i>${base}</i>${sub ? `<sub>${sub}</sub>` : ""}`;
    });
}

function mathSvg(raw) {
  return mathOperators(raw)
    .replace(/\^(\d+)/g, '<tspan baseline-shift="super" font-size="72%">$1</tspan>')
    .replace(MATH_TOKEN_RE, (token) => {
      const [base, sub] = MATH_SYMBOLS[token];
      return `<tspan font-style="italic">${base}</tspan>${sub ? `<tspan baseline-shift="sub" font-size="72%">${sub}</tspan>` : ""}`;
    });
}

function currentMeta() {
  return state.byCode.get(state.currentCode);
}

function statusInfo(status) {
  const map = {
    "SATURATION": { cls: "sat", label: "SATURATION · ภายในแบบจำลอง" },
    "CUTOFF": { cls: "cutoff", label: "CUTOFF · IDQ = 0 mA" },
    "WARNING: MODEL_NOT_APPLICABLE": { cls: "warn", label: "WARNING · MODEL NOT APPLICABLE" },
    "WARNING: NO_PHYSICAL_ROOT": { cls: "warn", label: "WARNING · NO PHYSICAL ROOT" },
    "INVALID: INPUT": { cls: "bad", label: "INVALID · INPUT" },
  };
  return map[status] || { cls: "", label: status || "UNKNOWN" };
}

/* ---------- Load & case selection ---------- */

async function init() {
  $("#param-form").addEventListener("submit", (event) => {
    event.preventDefault();
    analyzeNow();
  });
  $("#reset-btn").addEventListener("click", resetCurrent);
  try {
    const response = await fetch("/api/cases");
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || `HTTP ${response.status}`);
    state.cases = payload.cases || [];
    state.byCode = new Map(state.cases.map((item) => [item.code, item]));
    renderCaseList();
    const initial = state.byCode.has("EE02") ? "EE02" : state.cases[0]?.code;
    if (initial) selectCase(initial);
  } catch (error) {
    showError(`โหลดรายการกรณีไม่สำเร็จ: ${error.message}`);
  }
}

const BIAS_SHORT = {
  "Fixed Bias": "Fixed",
  "Self-Bias": "Self",
  "Voltage-Divider Bias": "Divider",
  "Drain-to-Gate Feedback": "Feedback",
};

function renderCaseList() {
  const list = $("#case-list");
  list.innerHTML = "";
  for (const item of state.cases) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "case-btn";
    button.dataset.code = item.code;
    button.setAttribute("role", "option");
    button.title = item.description;
    button.innerHTML = `
      <span class="code">${esc(item.code)}</span>
      <span>
        <span class="case-name">${esc(item.family)}</span>
        <span class="case-bias">${esc(BIAS_SHORT[item.bias_label] || item.bias_label)}</span>
      </span>`;
    button.addEventListener("click", () => selectCase(item.code));
    list.appendChild(button);
  }
}

function selectCase(code) {
  const meta = state.byCode.get(code);
  if (!meta) return;
  clearTimeout(state.timer);
  state.currentCode = code;
  document.querySelectorAll(".case-btn").forEach((button) => {
    const active = button.dataset.code === code;
    button.classList.toggle("active", active);
    button.setAttribute("aria-selected", active ? "true" : "false");
  });
  $("#case-title").textContent = meta.title;
  $("#case-description").textContent = meta.description;
  $("#schematic-caption").textContent = meta.description;
  renderInputs(meta, meta.defaults);
  clearFormError();
  renderSchematic(meta.family, meta.bias, meta.defaults, null);
  analyzeNow();
}

function renderInputs(meta, values) {
  const container = $("#param-fields");
  container.innerHTML = meta.inputs.map((input) => {
    const value = values?.[input.id] ?? meta.defaults[input.id];
    return `
      <div class="field">
        <div class="field-label">
          <label for="param-${esc(input.id)}">${esc(input.label)} <span class="unit">(${esc(input.unit)})</span></label>
          <span class="field-hint" id="hint-${esc(input.id)}">${esc(input.hint)}</span>
        </div>
        <input id="param-${esc(input.id)}" name="${esc(input.id)}" data-param="${esc(input.id)}"
               type="number" inputmode="decimal" step="${input.step}" value="${value}"
               aria-describedby="hint-${esc(input.id)}">
      </div>`;
  }).join("");
  container.querySelectorAll("input").forEach((input) => {
    input.addEventListener("input", scheduleAnalyze);
    input.addEventListener("change", scheduleAnalyze);
  });
}

function resetCurrent() {
  const meta = currentMeta();
  if (!meta) return;
  clearTimeout(state.timer);
  renderInputs(meta, meta.defaults);
  clearFormError();
  renderSchematic(meta.family, meta.bias, meta.defaults, null);
  analyzeNow();
}

function collectParams() {
  const meta = currentMeta();
  if (!meta) throw new Error("ยังไม่ได้เลือกกรณีวงจร");
  const params = {};
  for (const input of meta.inputs) {
    const element = document.querySelector(`[data-param="${input.id}"]`);
    if (!element || element.value === "") {
      throw new Error(`กรุณากรอกค่า ${input.label}`);
    }
    const value = Number(element.value);
    if (!Number.isFinite(value)) {
      throw new Error(`ค่า ${input.label} ต้องเป็นตัวเลข`);
    }
    params[input.id] = value;
  }
  return params;
}

function scheduleAnalyze() {
  clearTimeout(state.timer);
  // Invalidate in-flight responses immediately so stale Q-points cannot flash.
  state.requestSeq += 1;
  state.timer = setTimeout(analyzeNow, 160);
}

async function analyzeNow() {
  clearTimeout(state.timer);
  if (!state.currentCode) return;
  let params;
  try {
    params = collectParams();
  } catch (error) {
    showFormError(error.message);
    showError(error.message);
    return;
  }
  clearFormError();
  const seq = ++state.requestSeq;
  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ case: state.currentCode, params }),
    });
    let payload = null;
    try {
      payload = await response.json();
    } catch (_) {
      payload = { error: "เซิร์ฟเวอร์ตอบกลับไม่ใช่ JSON" };
    }
    if (seq !== state.requestSeq) return;
    if (!response.ok) {
      const message = payload?.error || `HTTP ${response.status}`;
      showFormError(message);
      showError(message);
      return;
    }
    state.result = payload;
    renderResult(payload);
  } catch (error) {
    if (seq !== state.requestSeq) return;
    const message = `เชื่อมต่อเซิร์ฟเวอร์ไม่ได้: ${error.message}`;
    showFormError(message);
    showError(message);
  }
}

function showFormError(message) {
  const box = $("#form-error");
  box.textContent = message;
  box.hidden = false;
}

function clearFormError() {
  const box = $("#form-error");
  box.textContent = "";
  box.hidden = true;
}

function showError(message) {
  const badge = $("#status-badge");
  badge.className = "badge bad";
  badge.textContent = "INPUT ERROR";
  const warnings = $("#warnings");
  warnings.className = "warnings bad";
  warnings.hidden = false;
  warnings.innerHTML = `<strong>ไม่สามารถวิเคราะห์อินพุตชุดนี้ได้</strong><p>${esc(message)}</p>`;
  $("#q-cards").innerHTML = `<div class="empty-result" style="grid-column: 1 / -1">${esc(message)}</div>`;
  $("#node-grid").innerHTML = "";
  $("#steps").innerHTML = "";
  for (const id of ["#transfer-graph", "#load-graph"]) {
    $(id).innerHTML = `<div class="empty-result">${esc(message)}</div>`;
  }
}

/* ---------- Result rendering ---------- */

function renderResult(result) {
  const meta = state.byCode.get(result.case.code);
  $("#case-title").textContent = result.case.title || meta?.title || result.case.code;
  $("#case-description").textContent = meta?.description || "";
  $("#schematic-caption").textContent = meta?.description || "";

  const badge = $("#status-badge");
  const info = statusInfo(result.status);
  badge.className = `badge math ${info.cls}`;
  badge.innerHTML = mathHtml(info.label);

  renderWarnings(result.warnings, result.status);
  renderQpoint(result);
  renderSteps(result.steps);
  $("#transfer-title").textContent = result.graphs.transfer.title;
  $("#load-title").textContent = result.graphs.load.title;
  renderChart($("#transfer-graph"), result.graphs.transfer, "จุดตัด Device Transfer Curve กับ Bias Line ให้ (VGSQ, IDQ) ของวงจร");
  renderChart($("#load-graph"), result.graphs.load, "Q-point ต้องอยู่บนเส้นโหลด VDS = VDD − ID·(RD + RS)");
  renderSchematic(result.schematic.family, result.schematic.bias, result.params, result);
}

function renderWarnings(warnings, status) {
  const box = $("#warnings");
  if (!warnings || warnings.length === 0) {
    box.hidden = true;
    box.className = "warnings";
    box.innerHTML = "";
    return;
  }
  const invalid = status.startsWith("INVALID");
  box.className = `warnings${invalid ? " bad" : ""}`;
  box.hidden = false;
  box.innerHTML = `
    <strong>${invalid ? "อินพุตไม่ผ่านเงื่อนไขของแบบจำลอง" : "ข้อควรระวังจากแบบจำลอง"}</strong>
    <ul>${warnings.map((warning) => `<li class="math">${mathHtml(warning)}</li>`).join("")}</ul>`;
}

function renderQpoint(result) {
  const q = result.qpoint;
  const cards = $("#q-cards");
  const nodes = $("#node-grid");
  if (!q) {
    cards.innerHTML = `<div class="empty-result" style="grid-column: 1 / -1">ไม่สามารถระบุ Q-point จากอินพุตชุดนี้ได้ — ดูสาเหตุในกล่องข้อความด้านบน</div>`;
    nodes.innerHTML = "";
    return;
  }

  const isCutoff = result.status === "CUTOFF";
  const isWarning = result.status.startsWith("WARNING");
  const mainCards = [
    {
      label: "IDQ",
      value: q.idq_ma,
      unit: "mA",
      sub: isCutoff ? "Cutoff — ไม่มีกระแส Drain" : "กระแส Drain ที่จุดทำงาน",
      highlight: true,
    },
    {
      label: "VGSQ",
      value: q.vgsq_v,
      unit: "V",
      sub: "แรงดัน Gate–Source ที่จุดทำงาน",
      highlight: false,
    },
    {
      label: "VDSQ",
      value: q.vdsq_v,
      unit: "V",
      sub: isWarning ? "ค่า candidate — ยังไม่ยืนยันว่าใช้งานได้" : "แรงดัน Drain–Source ที่จุดทำงาน",
      highlight: !isWarning,
    },
  ];
  cards.innerHTML = mainCards.map((card) => `
    <div class="q-card ${card.highlight ? "highlight" : ""}">
      <div class="metric-label math">${mathHtml(card.label)}</div>
      <div class="metric-value">${fmt(card.value)}<small>${esc(card.unit)}</small></div>
      <div class="metric-sub">${esc(card.sub)}</div>
    </div>`).join("");

  const limitLabel = result.case.family === "e-MOSFET" ? "VGSQ − VT" : "VGSQ − VP";
  const regionText = isCutoff
    ? "Cutoff (ไม่นำกระแส)"
    : isWarning
      ? "ไม่ผ่าน Saturation"
      : "Saturation ผ่าน";
  const nodeItems = [
    ["VG", `${fmt(q.vg_v)} V`],
    ["VS", `${fmt(q.vs_v)} V`],
    ["VD", `${fmt(q.vd_v)} V`],
    [limitLabel, isCutoff ? "— (Cutoff)" : `${fmt(q.region_limit_v)} V`],
    ["VDS Margin", isCutoff ? "N/A" : `${fmt(q.vds_margin_v)} V`],
    ["Operating Region", regionText],
  ];
  nodes.innerHTML = nodeItems.map(([label, value]) => `
    <div class="node-item">
      <div class="node-label math">${mathHtml(label)}</div>
      <div class="node-value">${esc(value)}</div>
    </div>`).join("");
}

function renderSteps(steps) {
  $("#steps").innerHTML = (steps || []).map((step) => `
    <li>
      <strong>${esc(step.label)}</strong>
      <span class="math">${mathHtml(step.detail)}</span>
    </li>`).join("");
}

/* ---------- SVG graph renderer ---------- */

function niceTicks(min, max, target = 5) {
  const range = max - min;
  if (!(range > 0)) return [min];
  const raw = range / target;
  const magnitude = Math.pow(10, Math.floor(Math.log10(raw)));
  const normalized = raw / magnitude;
  let factor;
  if (normalized <= 1) factor = 1;
  else if (normalized <= 2) factor = 2;
  else if (normalized <= 2.5) factor = 2.5;
  else if (normalized <= 5) factor = 5;
  else factor = 10;
  const step = factor * magnitude;
  const start = Math.ceil(min / step - 1e-9) * step;
  const ticks = [];
  for (let value = start; value <= max + 1e-9 * Math.max(1, Math.abs(max)); value += step) {
    ticks.push(Math.round(value / step) * step);
    if (ticks.length > 24) break;
  }
  if (ticks.length === 0) ticks.push(min, max);
  return ticks;
}

function renderChart(container, graph, captionText) {
  const series = (graph.series || []).filter((item) => Array.isArray(item.points) && item.points.length >= 2);
  const qpoint = graph.qpoint;
  if (series.length === 0 && !qpoint) {
    container.innerHTML = `<div class="empty-result">ไม่มีข้อมูลสำหรับกราฟนี้</div>`;
    return;
  }

  const allPoints = series.flatMap((item) => item.points).concat(qpoint ? [qpoint] : []);
  const xs = allPoints.map((point) => Number(point[0])).filter(Number.isFinite);
  const ys = allPoints.map((point) => Number(point[1])).filter(Number.isFinite);
  let xmin = Array.isArray(graph.x_domain) ? Number(graph.x_domain[0]) : Math.min(...xs);
  let xmax = Array.isArray(graph.x_domain) ? Number(graph.x_domain[1]) : Math.max(...xs);
  if (!Number.isFinite(xmin) || !Number.isFinite(xmax) || xmax <= xmin) {
    xmin = Math.min(...xs);
    xmax = Math.max(...xs);
  }
  if (qpoint) {
    xmin = Math.min(xmin, Number(qpoint[0]));
    xmax = Math.max(xmax, Number(qpoint[0]));
  }
  if (!(xmax > xmin)) xmax = xmin + 1;

  let ymax = Math.max(Number(graph.y_max) || 0, ...ys, qpoint ? Number(qpoint[1]) : 0, 1) * 1.02;
  if (!(ymax > 0)) ymax = 1;

  const width = 560;
  const height = 300;
  const m = { left: 60, right: 16, top: 14, bottom: 44 };
  const plotW = width - m.left - m.right;
  const plotH = height - m.top - m.bottom;
  const xScale = (value) => m.left + ((Number(value) - xmin) / (xmax - xmin)) * plotW;
  const yScale = (value) => m.top + plotH - ((Number(value) - 0) / (ymax - 0)) * plotH;

  const xTicks = niceTicks(xmin, xmax, 6);
  const yTicks = niceTicks(0, ymax, 5);
  const parts = [];
  const clipId = `clip-${Math.random().toString(36).slice(2, 9)}`;

  parts.push(`<defs><clipPath id="${clipId}"><rect x="${m.left}" y="${m.top}" width="${plotW}" height="${plotH}"/></clipPath></defs>`);

  for (const tick of xTicks) {
    const x = xScale(tick);
    parts.push(`<line class="grid-line" x1="${x.toFixed(2)}" y1="${m.top}" x2="${x.toFixed(2)}" y2="${m.top + plotH}"/>`);
    parts.push(`<line class="axis" x1="${x.toFixed(2)}" y1="${m.top + plotH}" x2="${x.toFixed(2)}" y2="${m.top + plotH + 5}"/>`);
    parts.push(`<text class="tick-label" x="${x.toFixed(2)}" y="${m.top + plotH + 19}" text-anchor="middle">${trimNum(tick, 3)}</text>`);
  }
  for (const tick of yTicks) {
    const y = yScale(tick);
    parts.push(`<line class="grid-line" x1="${m.left}" y1="${y.toFixed(2)}" x2="${m.left + plotW}" y2="${y.toFixed(2)}"/>`);
    parts.push(`<line class="axis" x1="${m.left - 5}" y1="${y.toFixed(2)}" x2="${m.left}" y2="${y.toFixed(2)}"/>`);
    parts.push(`<text class="tick-label" x="${m.left - 9}" y="${(y + 3.5).toFixed(2)}" text-anchor="end">${trimNum(tick, 3)}</text>`);
  }

  parts.push(`<line class="axis" x1="${m.left}" y1="${m.top}" x2="${m.left}" y2="${m.top + plotH}"/>`);
  parts.push(`<line class="axis" x1="${m.left}" y1="${m.top + plotH}" x2="${m.left + plotW}" y2="${m.top + plotH}"/>`);
  parts.push(`<text class="axis-label" x="${(m.left + plotW / 2).toFixed(1)}" y="${height - 9}" text-anchor="middle">${mathSvg(graph.x_label)}</text>`);
  parts.push(`<text class="axis-label" x="14" y="${(m.top + plotH / 2).toFixed(1)}" text-anchor="middle" transform="rotate(-90 14 ${(m.top + plotH / 2).toFixed(1)})">${mathSvg(graph.y_label)}</text>`);

  parts.push(`<g clip-path="url(#${clipId})">`);
  for (const item of series) {
    const points = item.points.map((point) => `${xScale(point[0]).toFixed(2)},${yScale(point[1]).toFixed(2)}`).join(" ");
    parts.push(`<polyline points="${points}" fill="none" stroke="${esc(item.color || "#6f9077")}" stroke-width="2.7" stroke-linejoin="round" stroke-linecap="round" vector-effect="non-scaling-stroke"/>`);
  }
  parts.push(`</g>`);

  if (qpoint) {
    const qx = xScale(qpoint[0]);
    const qy = yScale(qpoint[1]);
    parts.push(`<line x1="${qx.toFixed(2)}" y1="${qy.toFixed(2)}" x2="${qx.toFixed(2)}" y2="${m.top + plotH}" stroke="#b9b7a4" stroke-width="1.4" stroke-dasharray="5 5"/>`);
    parts.push(`<line x1="${m.left}" y1="${qy.toFixed(2)}" x2="${qx.toFixed(2)}" y2="${qy.toFixed(2)}" stroke="#b9b7a4" stroke-width="1.4" stroke-dasharray="5 5"/>`);
    parts.push(`<circle cx="${qx.toFixed(2)}" cy="${qy.toFixed(2)}" r="6.2" fill="#3c473f" stroke="#fdfcf8" stroke-width="2.5"/>`);
    const alignEnd = qx > m.left + plotW * 0.66;
    const tx = alignEnd ? qx - 10 : qx + 10;
    const ty = qy < m.top + 26 ? qy + 21 : qy - 11;
    const qLabel = `Q (${trimNum(qpoint[0], 2)} V, ${trimNum(qpoint[1], 2)} mA)`;
    parts.push(`<text class="q-label" x="${tx.toFixed(2)}" y="${ty.toFixed(2)}" text-anchor="${alignEnd ? "end" : "start"}" paint-order="stroke" stroke="#fdfcf8" stroke-width="3">${esc(qLabel)}</text>`);
  } else {
    parts.push(`<text class="tick-label" x="${(m.left + plotW / 2).toFixed(1)}" y="${(m.top + plotH / 2).toFixed(1)}" text-anchor="middle">ไม่พบ Q-point ที่ใช้ได้สำหรับอินพุตชุดนี้</text>`);
  }

  const legendItems = series.map((item) => `
    <span class="legend-item" style="color:${esc(item.color || "#6f9077")}">
      <span class="legend-swatch"></span><span class="math" style="color:var(--muted)">${mathHtml(item.name)}</span>
    </span>`);
  if (qpoint) {
    legendItems.push(`<span class="legend-item"><span class="legend-swatch q"></span><span style="color:var(--muted)">Q-point</span></span>`);
  }

  const svg = `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${esc(graph.title)}">
    <title>${esc(graph.title)}</title>
    ${parts.join("\n")}
  </svg>`;
  container.innerHTML = `
    <div class="legend">${legendItems.join("")}</div>
    ${svg}
    ${captionText ? `<p class="graph-caption math">${mathHtml(captionText)}</p>` : ""}`;
}

/* ---------- SVG schematic renderer ---------- */

function resistorV(x, yTop, label, value, side = "right") {
  const tx = side === "right" ? x + 14 : x - 14;
  const anchor = side === "right" ? "start" : "end";
  return `
    <rect class="sch-comp" x="${x - 8}" y="${yTop}" width="16" height="34" rx="2"/>
    <text class="sch-label" x="${tx}" y="${yTop + 14}" text-anchor="${anchor}">${esc(label)}</text>
    <text class="sch-value" x="${tx}" y="${yTop + 28}" text-anchor="${anchor}">${esc(value)}</text>`;
}

function resistorH(xLeft, y, label, value) {
  return `
    <rect class="sch-comp" x="${xLeft}" y="${y - 8}" width="36" height="16" rx="2"/>
    <text class="sch-label" x="${xLeft + 18}" y="${y - 14}" text-anchor="middle">${esc(label)}</text>
    <text class="sch-value" x="${xLeft + 18}" y="${y + 25}" text-anchor="middle">${esc(value)}</text>`;
}

function junctionDot(x, y) {
  return `<circle class="sch-junction" cx="${x}" cy="${y}" r="3"/>`;
}

function schematicValue(value) {
  return `${trimNum(value, 2)} kΩ`;
}

/* Standard N-channel symbols, drain on top and source on the bottom:
   - JFET: solid channel, gate arrow pointing INTO the channel.
   - d-MOSFET: insulated gate, continuous channel, body arrow pointing INTO the channel.
   - e-MOSFET: insulated gate, broken 3-segment channel, body arrow pointing INTO the channel. */
function fetSymbol(family) {
  const CX = 252;
  const midY = 169;
  const channelTop = 143;
  const channelBottom = 195;
  const parts = [];

  // Drain and source leads
  parts.push(`<path class="sch-symbol" d="M${CX} 134 V${channelTop}"/>`);
  parts.push(`<path class="sch-symbol" d="M${CX} ${channelBottom} V204"/>`);

  if (family === "JFET") {
    parts.push(`<path class="sch-symbol sch-channel" d="M${CX} ${channelTop} V${channelBottom}"/>`);
    parts.push(`<path class="sch-symbol" d="M184 ${midY} H237"/>`);
    parts.push(`<path class="sch-symbol-fill" d="M250 ${midY} L236 ${midY - 7} L236 ${midY + 7} Z"/>`);
    parts.push(junctionDot(CX, midY));
    return parts.join("");
  }

  // Insulated gate plate separated from the channel
  const gateX = 230;
  parts.push(`<path class="sch-symbol" d="M184 ${midY} H${gateX}"/>`);
  parts.push(`<path class="sch-symbol" d="M${gateX} 147 V191"/>`);

  if (family === "d-MOSFET") {
    // Depletion mode: continuous channel
    parts.push(`<path class="sch-symbol sch-channel" d="M${CX} ${channelTop} V${channelBottom}"/>`);
  } else {
    // Enhancement mode: normally-off, broken channel (three segments)
    parts.push(`<path class="sch-symbol sch-channel" d="M${CX} ${channelTop} V157"/>`);
    parts.push(`<path class="sch-symbol sch-channel" d="M${CX} 162 V176"/>`);
    parts.push(`<path class="sch-symbol sch-channel" d="M${CX} 181 V${channelBottom}"/>`);
  }

  // Body/substrate lead tied to the source; arrow points into the channel (N-channel)
  parts.push(`<path class="sch-symbol sch-body" d="M${CX} ${midY} H274 V220 H${CX}"/>`);
  parts.push(`<path class="sch-symbol-fill" d="M${CX + 2} ${midY} L${CX + 16} ${midY - 6.5} L${CX + 16} ${midY + 6.5} Z"/>`);
  parts.push(junctionDot(CX, 220));
  return parts.join("");
}

function renderSchematic(family, bias, params, result) {
  const host = $("#schematic");
  if (!params) {
    host.innerHTML = "";
    return;
  }
  const vdd = Number(params.vdd_v);
  const rd = Number(params.rd_kohm);
  const rs = Number(params.rs_kohm || 0);
  const vg = Number(params.vg_v ?? 0);
  const rdLabel = schematicValue(rd);
  const rsLabel = schematicValue(rs);

  const familyLabel = family === "JFET"
    ? "JFET (N-channel)"
    : family === "d-MOSFET"
      ? "d-MOSFET (depletion)"
      : "e-MOSFET (enhancement)";
  const biasLabel = bias === "FEEDBACK"
    ? "Drain-to-Gate Feedback"
    : bias === "SELF"
      ? "Self-Bias"
      : bias === "DIVIDER"
        ? "Voltage-Divider Bias"
        : "Fixed Bias";

  const parts = [];
  const dots = [];

  // Headings
  parts.push(`<text class="sch-label" x="16" y="18">${esc(familyLabel)}</text>`);
  parts.push(`<text class="sch-label" x="16" y="33">${esc(biasLabel)}</text>`);
  parts.push(`<text class="sch-label" x="236" y="27" text-anchor="middle">VDD = ${esc(trimNum(vdd, 2))} V</text>`);

  // Supply rail, drain resistor RD, and drain lead
  parts.push(`<path class="sch-wire" d="M122 40 H312"/>`);
  parts.push(`<path class="sch-wire" d="M312 40 V54"/>`);
  parts.push(`<rect class="sch-comp" x="304" y="54" width="16" height="34" rx="2"/>`);
  parts.push(`<text class="sch-label" x="326" y="68">RD</text>`);
  parts.push(`<text class="sch-value" x="326" y="82">${esc(rdLabel)}</text>`);
  parts.push(`<path class="sch-wire" d="M312 88 V106 H252 V134"/>`);

  // Ground rail and ground symbol
  parts.push(`<path class="sch-wire" d="M122 286 H252"/>`);
  parts.push(`<path class="sch-wire" d="M187 286 V296 M177 296 H197 M181 301 H193 M185 306 H189"/>`);
  dots.push(junctionDot(187, 286));

  // Gate network for the selected bias topology
  if (bias === "FIXED") {
    parts.push(`<path class="sch-wire" d="M184 169 H122 V218"/>`);
    parts.push(`<circle class="sch-comp" cx="122" cy="230" r="12"/>`);
    const topSign = vg >= 0 ? "+" : "-";
    const bottomSign = vg >= 0 ? "-" : "+";
    parts.push(`<text class="sch-sign" x="139" y="225">${topSign}</text>`);
    parts.push(`<text class="sch-sign" x="139" y="245">${bottomSign}</text>`);
    parts.push(`<text class="sch-label" x="102" y="226" text-anchor="end">VG</text>`);
    parts.push(`<text class="sch-value" x="102" y="240" text-anchor="end">${esc(trimNum(vg, 3))} V</text>`);
    parts.push(`<path class="sch-wire" d="M122 242 V286"/>`);
  } else if (bias === "SELF") {
    const rgLabel = schematicValue(Number(params.rg_kohm || 0));
    parts.push(`<path class="sch-wire" d="M184 169 H122 V196"/>`);
    parts.push(resistorV(122, 196, "RG", rgLabel, "right"));
    parts.push(`<path class="sch-wire" d="M122 230 V286"/>`);
  } else if (bias === "DIVIDER") {
    const r1 = schematicValue(Number(params.r1_kohm));
    const r2 = schematicValue(Number(params.r2_kohm));
    parts.push(`<path class="sch-wire" d="M122 40 V54"/>`);
    parts.push(resistorV(122, 54, "R1", r1, "right"));
    parts.push(`<path class="sch-wire" d="M122 88 V228"/>`);
    parts.push(`<path class="sch-wire" d="M122 169 H184"/>`);
    parts.push(resistorV(122, 228, "R2", r2, "right"));
    parts.push(`<path class="sch-wire" d="M122 262 V286"/>`);
    dots.push(junctionDot(122, 169));
  } else if (bias === "FEEDBACK") {
    const rgLabel = schematicValue(Number(params.rg_kohm || 0));
    parts.push(`<path class="sch-wire" d="M184 169 H130 V106 H146"/>`);
    parts.push(resistorH(146, 106, "RG", rgLabel));
    parts.push(`<path class="sch-wire" d="M182 106 H252"/>`);
    dots.push(junctionDot(252, 106));
  }

  // Source resistor (or a direct source-to-ground connection)
  if (rs > 0) {
    parts.push(`<path class="sch-wire" d="M252 204 V228"/>`);
    parts.push(resistorV(252, 228, "RS", rsLabel, "right"));
    parts.push(`<path class="sch-wire" d="M252 262 V286"/>`);
  } else {
    parts.push(`<path class="sch-wire" d="M252 204 V286"/>`);
    parts.push(`<text class="sch-muted" x="264" y="252">RS = 0 · source grounded</text>`);
  }

  // Device symbol
  parts.push(fetSymbol(family));

  // Pin labels
  parts.push(`<text class="sch-muted" x="240" y="130" text-anchor="end">D</text>`);
  parts.push(`<text class="sch-muted" x="240" y="216" text-anchor="end">S</text>`);
  parts.push(`<text class="sch-muted" x="196" y="158">G</text>`);

  // Junction dots on top of the wires
  parts.push(dots.join(""));

  // Live Q annotation
  if (result?.qpoint) {
    const q = result.qpoint;
    parts.push(`<text class="sch-value" x="16" y="318">IDQ = ${fmt(q.idq_ma, 2)} mA · VGSQ = ${fmt(q.vgsq_v, 2)} V · VDSQ = ${fmt(q.vdsq_v, 2)} V</text>`);
  }

  host.innerHTML = `<svg viewBox="0 0 440 326" role="img" aria-label="Schematic ${esc(family)} ${esc(bias)}">
    <title>${esc(familyLabel)} — ${esc(biasLabel)}</title>
    ${parts.join("\n")}
  </svg>`;
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", init);
} else {
  init();
}
