// clouddesk: dashboard frame, shared helpers, label dictionary and the COT panel.
// Panel list lives in panels.js; every other panel is in panel-<id>.js and registers in RENDER.
"use strict";

const LOC = "en-US";
const fmt = new Intl.NumberFormat(LOC);
const f0 = (v) => (v == null ? "–" : fmt.format(Math.round(v)));
const f1 = (v) => (v == null ? "–" : v.toLocaleString(LOC, { minimumFractionDigits: 1, maximumFractionDigits: 1 }));
const f2 = (v) => (v == null ? "–" : v.toLocaleString(LOC, { minimumFractionDigits: 2, maximumFractionDigits: 2 }));
const sg = (v) => (v == null ? "–" : (v > 0 ? "+" : v < 0 ? "−" : "") + f0(Math.abs(v)));
const el = (tag, attrs = {}, html = "") => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  e.innerHTML = html;
  return e;
};
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

// All times are shown in Western Indonesia Time (UTC+7); the footer says so once.
function jamWIB(iso) {
  return new Date(iso).toLocaleString("en-GB", { timeZone: "Asia/Jakarta", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}
function tglPendek(s) {
  return new Date(s + "T00:00:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
}

// ------------------------------------------------------------ labels from the pipelines

// The pipelines write some labels in Indonesian; they are translated here so the stored data
// and its history stay unchanged.
const KAMUS = {
  // BLS categories and figures
  "Harga & inflasi": "Prices & Inflation", "Produktivitas": "Productivity", "Tenaga kerja": "Employment",
  "Tenaga kerja daerah": "Regional Employment", "Upah & kompensasi": "Pay & Benefits",
  "Biaya tenaga kerja per unit, q/q tahunan %": "Unit labor costs, q/q annualized %",
  "CPI inti m/m": "Core CPI m/m", "CPI inti y/y": "Core CPI y/y", "ECI 12 bulan %": "ECI, 12-month %",
  "ECI kuartalan %": "ECI, quarterly %", "Harga ekspor m/m": "Export prices m/m", "Harga impor m/m": "Import prices m/m",
  "Harga ekspor y/y": "Export prices y/y", "Harga impor y/y": "Import prices y/y",
  "Lowongan kerja (ribu)": "Job openings (thousands)", "Median upah mingguan (USD)": "Median weekly earnings (USD)",
  "Median upah mingguan y/y": "Median weekly earnings y/y", "PPI ex pangan & energi y/y": "PPI ex food & energy y/y",
  "Partisipasi angkatan kerja %": "Labor force participation %", "Payroll nonfarm, perubahan (ribu)": "Nonfarm payrolls, change (thousands)",
  "Produktivitas nonfarm, q/q tahunan %": "Nonfarm productivity, q/q annualized %", "Tingkat pengangguran %": "Unemployment rate %",
  "Upah per jam m/m": "Average hourly earnings m/m", "Upah per jam y/y": "Average hourly earnings y/y",
  "Upah riil per jam m/m": "Real hourly earnings m/m", "Upah riil per jam y/y": "Real hourly earnings y/y",
  // economic data
  "Breakeven 10 tahun": "10-Year Breakeven", "Breakeven 5 tahun": "5-Year Breakeven", "CPI inti": "Core CPI",
  "Chicago Fed, kondisi keuangan": "Chicago Fed Financial Conditions", "Cleveland Fed, ekspektasi 10th": "Cleveland Fed 10Y Inflation Expectations",
  "Dollar index, broad (Fed)": "Broad Dollar Index (Fed)", "High yield OAS spread": "High Yield OAS",
  "Klaim pengangguran awal": "Initial Jobless Claims", "Neraca Fed": "Fed Balance Sheet",
  "Nonfarm payrolls (perubahan)": "Nonfarm Payrolls", "PCE inti": "Core PCE", "PPI inti": "Core PPI",
  "Reverse repo overnight": "Overnight Reverse Repo", "Tingkat pengangguran": "Unemployment Rate",
  "U. Michigan, ekspektasi 1th": "U. Michigan 1Y Inflation Expectations", "Upah per jam (YoY)": "Average Hourly Earnings (YoY)",
  "5y5y forward inflation": "5y5y Forward Inflation",
  "indeks": "index", "juta $": "$M", "miliar $": "$B", "orang": "", "ribu": "K", "poin": "pts",
  "jatuh di hari libur AS — tanggal sebenarnya bergeser": "Falls on a U.S. holiday; date may shift",
  // FOMC projections
  "Inflasi PCE": "PCE inflation", "Inflasi PCE inti": "Core PCE inflation", "Pengangguran": "Unemployment rate",
  "Pertumbuhan PDB riil": "Real GDP growth", "Suku bunga Fed (akhir tahun)": "Federal funds rate (year-end)",
  // prices and rates
  "Emas (COMEX)": "Gold (COMEX)", "Indeks dolar (DXY)": "U.S. Dollar Index (DXY)", "Minyak WTI": "WTI Crude Oil",
  "Perak (COMEX)": "Silver (COMEX)", "Kurva 2s10s": "2s10s Curve", "Real yield 10Y (TIPS)": "10Y Real Yield (TIPS)",
  "Nominal 10Y": "10Y Nominal Yield", "Breakeven 10Y": "10Y Breakeven",
  // COT
  "Emas": "Gold", "USD (indeks)": "USD Index",
  // NBC, WEF, Fed and White House categories
  "Ekonomi": "Economy", "Iran": "Iran", "Lainnya": "Other", "Minyak": "Oil", "Partai & Kongres": "Parties & Congress",
  "Pemerintahan & kebijakan": "Government & Policy", "Perang": "War", "Presiden AS": "U.S. President", "Suku bunga": "Interest Rates",
  "AI & teknologi": "AI & Technology", "Ekonomi & keuangan": "Economy & Finance", "Geopolitik & perdagangan": "Geopolitics & Trade",
  "Iklim & energi": "Climate & Energy", "Kerja & masyarakat": "Work & Society",
  "Ekonomi & fiskal": "Economy & Fiscal", "Emas & logam": "Gold & Metals", "Energi & minyak": "Energy & Oil",
  "Imigrasi & perbatasan": "Immigration & Border", "Iran & Timur Tengah": "Iran & Middle East", "Kebijakan moneter": "Monetary Policy",
  "Kesaksian di Kongres": "Testimony", "Penegakan hukum": "Enforcement Actions", "Pertahanan & keamanan": "Defense & Security",
  "Pidato": "Speeches", "Regulasi & pengawasan bank": "Banking Regulation", "Rilis lain": "Other Announcements",
  "Riset (FEDS Notes)": "FEDS Notes", "Suku bunga & moneter": "Rates & Monetary Policy", "Tarif & dagang": "Tariffs & Trade",
  "Artikel": "Articles", "Briefing & pernyataan": "Briefings & Statements", "Fact sheet": "Fact Sheets",
  "Memorandum presiden": "Presidential Memoranda", "Nominasi & penunjukan": "Nominations & Appointments",
  "Perintah eksekutif": "Executive Orders", "Proklamasi": "Proclamations", "Rilis": "Releases", "Tindakan presiden lain": "Other Presidential Actions",
};
const BULAN_ID = { Mei: "May", Agu: "Aug", Okt: "Oct", Des: "Dec" };
function T(s) {
  if (s == null) return "";
  if (Object.prototype.hasOwnProperty.call(KAMUS, s)) return KAMUS[s];
  return String(s).replace(/\b(Mei|Agu|Okt|Des)\b/g, (m) => BULAN_ID[m]).replace("(awal)", "(preliminary)").replace("(revisi)", "(revised)");
}

// ------------------------------------------------------------ line chart (one series, one axis)

function grafikGaris(wadah, { x, y, judul, satuan, nol = false, yMin, yMax, fmtY = f0 }) {
  // Drawn in real pixels (viewBox = rendered size) and redrawn on resize, so axis text never stretches.
  const pts = x.map((t, i) => [t, y[i]]).filter((p) => p[1] != null);
  if (pts.length < 2) { wadah.append(el("p", { class: "kosong" }, "Not enough data")); return; }
  const ys = pts.map((p) => p[1]);
  let lo = yMin ?? Math.min(...ys, nol ? 0 : Infinity), hi = yMax ?? Math.max(...ys, nol ? 0 : -Infinity);
  if (yMin == null || yMax == null) { const pad = (hi - lo) * 0.06 || 1; if (yMin == null) lo -= pad; if (yMax == null) hi += pad; }
  const kasar = (hi - lo) / 4, p10 = Math.pow(10, Math.floor(Math.log10(kasar)));
  const step = [1, 2, 2.5, 5, 10].map((k) => k * p10).find((k) => k >= kasar);
  if (yMin == null) lo = Math.floor(lo / step) * step;
  if (yMax == null) hi = Math.ceil(hi / step) * step;
  const ticks = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + step / 1e6; v += step) ticks.push(v);
  const tahun = []; let last = "";
  pts.forEach((p, i) => { const yr = p[0].slice(0, 4); if (yr !== last) { tahun.push([i, yr]); last = yr; } });

  const kotak = el("div", { class: "grafik-wadah" });
  wadah.append(kotak);
  const tip = document.getElementById("tip");
  let lebarLalu = 0;
  const gambar = () => {
    const rem = parseFloat(getComputedStyle(document.documentElement).fontSize) || 14;
    const W = Math.max(280, Math.round(kotak.clientWidth || 640)), H = Math.round(rem * 16);
    const m = { l: Math.round(rem * 4.2), r: 12, t: 10, b: Math.round(rem * 1.9) };
    const sx = (i) => m.l + (i / (pts.length - 1)) * (W - m.l - m.r);
    const sy = (v) => m.t + (1 - (v - lo) / (hi - lo)) * (H - m.t - m.b);
    let s = `<svg class="grafik" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="${esc(judul)}">`;
    ticks.forEach((v) => { s += `<line class="gridln" x1="${m.l}" x2="${W - m.r}" y1="${sy(v)}" y2="${sy(v)}"/><text x="${m.l - 6}" y="${sy(v) + 4}" text-anchor="end">${fmtY(v)}</text>`; });
    if (nol && lo < 0 && hi > 0) s += `<line class="nol" x1="${m.l}" x2="${W - m.r}" y1="${sy(0)}" y2="${sy(0)}"/>`;
    tahun.forEach(([i, yr], k) => { if (k > 0 || i > 8) s += `<text x="${sx(i)}" y="${H - 6}" text-anchor="middle">${yr}</text>`; });
    s += `<path class="garis" d="${pts.map((p, i) => (i ? "L" : "M") + sx(i).toFixed(1) + " " + sy(p[1]).toFixed(1)).join("")}"/>`;
    s += `<line class="silang" y1="${m.t}" y2="${H - m.b}" x1="-10" x2="-10"/><circle class="titik" r="4" cx="-10" cy="-10"/>`;
    s += `<rect x="${m.l}" y="0" width="${W - m.l - m.r}" height="${H}" fill="transparent"/></svg>`;
    kotak.innerHTML = s;
    const svg = kotak.firstElementChild, garis = svg.querySelector(".silang"), titik = svg.querySelector(".titik");
    svg.addEventListener("pointermove", (ev) => {
      const r = svg.getBoundingClientRect();
      const vx = ((ev.clientX - r.left) / r.width) * W;
      const i = Math.max(0, Math.min(pts.length - 1, Math.round(((vx - m.l) / (W - m.l - m.r)) * (pts.length - 1))));
      const X = sx(i), Y = sy(pts[i][1]);
      garis.setAttribute("x1", X); garis.setAttribute("x2", X); titik.setAttribute("cx", X); titik.setAttribute("cy", Y);
      tip.innerHTML = `${tglPendek(pts[i][0])}<br><b>${fmtY(pts[i][1])}</b> ${esc(satuan)}`;
      tip.hidden = false;
      const tx = Math.min(ev.clientX + 12, window.innerWidth - tip.offsetWidth - 8);
      tip.style.left = tx + "px"; tip.style.top = ev.clientY - tip.offsetHeight - 10 + "px";
    });
    svg.addEventListener("pointerleave", () => { tip.hidden = true; garis.setAttribute("x1", -10); garis.setAttribute("x2", -10); titik.setAttribute("cx", -10); });
  };
  gambar();
  new ResizeObserver(() => {
    const w = kotak.clientWidth;
    if (w && Math.abs(w - lebarLalu) > 4) { lebarLalu = w; gambar(); }
  }).observe(kotak);

  // table view for accessibility
  const det = el("details", { class: "tabel" }, `<summary>View as table</summary>`);
  const gul = el("div", { class: "gulir" });
  gul.innerHTML = `<table><thead><tr><th>Date</th><th class="n">${esc(satuan)}</th></tr></thead><tbody>` +
    pts.slice().reverse().map((p) => `<tr><td>${p[0]}</td><td class="n">${fmtY(p[1])}</td></tr>`).join("") + `</tbody></table>`;
  det.append(gul);
  wadah.append(det);
}

// ------------------------------------------------------------ COT panel

const nadaIndex = (v) => (v == null ? "–" : v >= 80 ? "Crowded long" : v <= 20 ? "Crowded short" : "Neutral");
function tileIndex(lab, v) {
  return `<div class="tile"><div class="lab">COT Index ${lab}</div><div class="hero">${f1(v)}</div>` +
    `<div class="dlt">${nadaIndex(v)}</div><div class="meter"><i style="left:20%"></i><i style="left:80%"></i><span style="width:${v ?? 0}%"></span></div></div>`;
}

// One market: a card per report (main report first) + charts for the main group.
function kartuPasar(g, P) {
  for (const key of [P.utama, "legacy_combined"]) {
    const L = P.laporan[key];
    if (!L) continue;
    const utama = L.tabel[0], isUtama = key === P.utama;
    const k = el("section", { class: "kartu" + (isUtama ? " lebar" : "") });
    k.innerHTML = `<h2>${esc(P.kontrak)} · ${esc(L.judul)}</h2>` +
      `<p class="ket">As of ${tglPendek(L.report_date)}</p>` +
      `<div class="tile-baris">` +
        `<div class="tile"><div class="lab">${esc(utama.nama)} net</div><div class="hero">${sg(utama.net)}</div><div class="dlt">${sg(utama.chg_net)} vs prior report</div></div>` +
        `<div class="tile"><div class="lab">Open interest</div><div class="hero">${f0(L.oi)}</div><div class="dlt">${sg(L.chg_oi)} vs prior report</div></div>` +
        tileIndex("1Y", L.index_1y) + tileIndex("3Y", L.index_3y) +
      `</div>` +
      `<div class="gulir"><table><thead><tr><th>Category</th><th class="n">Long</th><th class="n">Short</th><th class="n">Net</th><th class="n">% of OI</th><th class="n">Net change</th></tr></thead><tbody>` +
      L.tabel.map((r) => `<tr><td>${esc(r.nama)}</td><td class="n">${f0(r.long)}</td><td class="n">${f0(r.short)}</td><td class="n">${sg(r.net)}</td><td class="n">${r.pct_oi == null ? "–" : f1(r.pct_oi) + "%"}</td><td class="n">${sg(r.chg_net)}</td></tr>`).join("") +
      `</tbody></table></div>`;
    g.append(k);

    if (isUtama && L.seri) {
      const c1 = el("section", { class: "kartu" }, `<h2>${esc(utama.nama)} net · ${esc(T(P.label))} · 3 years</h2>`);
      grafikGaris(c1, { x: L.seri.tanggal, y: L.seri[L.index_on], judul: utama.nama + " net " + T(P.label), satuan: "contracts", nol: true });
      const c2 = el("section", { class: "kartu" }, `<h2>COT Index (1Y) · ${esc(T(P.label))}</h2>`);
      grafikGaris(c2, { x: L.seri.tanggal, y: L.seri[L.index_on + "_index_1y"], judul: "COT Index 1Y " + T(P.label), satuan: "index", yMin: 0, yMax: 100, fmtY: f1 });
      g.append(c1, c2);
    }
  }
}

function renderCot(isi, d) {
  // older cot.json (gold only) has no `pasar`: wrap it as a single market.
  const pasar = d.pasar || [{ id: "gold", label: "Emas", kontrak: d.kontrak, utama: "disagg_combined", laporan: d.laporan }];
  const g = el("div", { class: "grid" });

  const kr = el("section", { class: "kartu lebar" });
  kr.innerHTML = `<h2>Speculative Positioning · All Markets</h2>` +
    `<div class="gulir"><table><thead><tr><th>Market</th><th>Group</th><th class="n">Net</th><th class="n">Net change</th><th class="n">% of OI</th><th class="n">Index 1Y</th><th class="n">Index 3Y</th><th>Positioning</th><th>As of</th></tr></thead><tbody>` +
    pasar.map((P) => {
      const L = P.laporan[P.utama], u = L.tabel[0];
      return `<tr data-id="${esc(P.id)}" style="cursor:pointer"><td><b>${esc(T(P.label))}</b></td><td>${esc(u.nama)}</td><td class="n">${sg(u.net)}</td><td class="n">${sg(u.chg_net)}</td>` +
        `<td class="n">${u.pct_oi == null ? "–" : f1(u.pct_oi) + "%"}</td><td class="n">${f1(L.index_1y)}</td><td class="n">${f1(L.index_3y)}</td><td>${nadaIndex(L.index_3y)}</td><td>${tglPendek(L.report_date)}</td></tr>`;
    }).join("") + `</tbody></table></div>`;
  g.append(kr);

  const kp = el("section", { class: "kartu lebar" }, `<h2>Market Detail</h2>`);
  const baris = el("div", { class: "saring", role: "group", "aria-label": "Select market" });
  kp.append(baris);
  g.append(kp);
  const rinci = el("div", { class: "grid lebar" });
  g.append(rinci);

  let pilih = sessionStorage.getItem("cot-pasar");
  if (!pasar.some((P) => P.id === pilih)) pilih = pasar[0].id;
  const gambar = () => {
    sessionStorage.setItem("cot-pasar", pilih);
    for (const b of baris.children) { const on = b.dataset.id === pilih; b.setAttribute("aria-pressed", on); b.style.borderColor = on ? "var(--accent)" : ""; }
    for (const tr of kr.querySelectorAll("tr[data-id]")) tr.style.background = tr.dataset.id === pilih ? "var(--surface-2)" : "";
    rinci.innerHTML = "";
    kartuPasar(rinci, pasar.find((P) => P.id === pilih));
  };
  for (const P of pasar) {
    const b = el("button", { class: "pil", type: "button", "data-id": P.id }, `<b>${esc(T(P.label))}</b>`);
    b.onclick = () => { pilih = P.id; gambar(); };
    baris.append(b);
  }
  for (const tr of kr.querySelectorAll("tr[data-id]")) tr.onclick = () => { pilih = tr.dataset.id; gambar(); kp.scrollIntoView({ behavior: "smooth", block: "start" }); };

  isi.append(g);
  gambar();
}
RENDER.cot = renderCot;

// ------------------------------------------------------------ frame

async function muat() {
  const PANEL = window.PANEL;
  const tab = document.getElementById("tab"), isi = document.getElementById("isi");
  const hasil = {};
  await Promise.all(PANEL.filter((p) => p.file).map(async (p) => {
    try {
      const r = await fetch(p.file + "?t=" + Date.now(), { cache: "no-store" });
      if (!r.ok) throw new Error(r.status);
      hasil[p.id] = { data: await r.json() };
    } catch (e) { hasil[p.id] = { err: e }; }
  }));
  const konteks = { hasil, PANEL };

  const buka = (id) => {
    for (const b of tab.children) b.setAttribute("aria-selected", b.dataset.id === id);
    isi.innerHTML = "";
    const p = PANEL.find((x) => x.id === id), h = hasil[id];
    if (!p.gabungan && (!h || h.err)) { isi.append(el("p", { class: "kosong" }, "Data is temporarily unavailable.")); return; }
    RENDER[p.id](isi, h ? h.data : null, konteks);
    if (p.sumber) isi.append(el("p", { class: "ket", style: "margin:1rem 0 0" },
      `Source: ${esc(p.sumber)}${h && h.data && h.data.dibuat_utc ? " · Updated " + jamWIB(h.data.dibuat_utc) : ""}`));
    if (location.hash !== "#" + id) history.replaceState(null, "", "#" + id);
    window.scrollTo(0, 0);
  };
  for (const p of PANEL) {
    const b = el("button", { role: "tab", "data-id": p.id }, esc(p.nama));
    b.onclick = () => buka(p.id);
    tab.append(b);
  }
  // #id links (overview tiles) open the matching tab.
  window.addEventListener("hashchange", () => { const id = location.hash.slice(1); if (PANEL.some((p) => p.id === id)) buka(id); });
  const awal = location.hash.slice(1);
  buka(PANEL.some((p) => p.id === awal) ? awal : PANEL[0].id);
}
// Runs after every <script> (including panel-*.js) has loaded.
document.addEventListener("DOMContentLoaded", muat);
