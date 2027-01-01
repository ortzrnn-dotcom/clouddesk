// Rates & Macro: reads data/macro.json (pipelines/macrodesk/ringkas.py).
"use strict";

RENDER.macro = function (isi, d) {
  const g = el("div", { class: "grid" });
  const bp = (v, sat) => (v == null ? "–" : sat === "bp" ? sg(v) + " bp" : (v > 0 ? "+" : v < 0 ? "−" : "") + f0(Math.abs(v) * 100) + " bp");
  const nilai = (t) => (t.nilai == null ? "–" : t.satuan === "bp" ? f0(t.nilai) + " bp" : f2(t.nilai) + "%");

  const k1 = el("section", { class: "kartu lebar" });
  k1.innerHTML = `<h2>U.S. Rates and Inflation Expectations</h2>` +
    `<p class="ket">As of ${tglPendek(d.curve_date)}</p>` +
    `<div class="tile-baris">` + d.tiles.map((t) =>
      `<div class="tile"><div class="lab">${esc(T(t.label))}</div><div class="hero">${nilai(t)}</div>` +
      `<div class="dlt">1D ${bp(t.d1, t.satuan)} · 20D ${bp(t.d20, t.satuan)}</div>` +
      `<div class="dlt">1Y percentile: ${t.persentil_1y == null ? "–" : f0(t.persentil_1y)}</div>` +
      `<div class="meter"><span style="width:${t.persentil_1y ?? 0}%"></span></div></div>`).join("") +
    `</div>`;
  g.append(k1);

  const seri = d.seri;
  const c1 = el("section", { class: "kartu" }, `<h2>10Y Real Yield · 1 Year</h2>`);
  grafikGaris(c1, { x: seri.tanggal, y: seri.real_10Y, judul: "10Y real yield", satuan: "%", fmtY: f2 });
  const c2 = el("section", { class: "kartu" }, `<h2>10Y Breakeven Inflation · 1 Year</h2>`);
  grafikGaris(c2, { x: seri.tanggal, y: seri.be_10Y, judul: "10Y breakeven", satuan: "%", fmtY: f2 });
  g.append(c1, c2);

  const kb = d.kebijakan;
  const sah = kb.hike_prob_ok === 1;
  const k2 = el("section", { class: "kartu" });
  k2.innerHTML = `<h2>Fed Policy Expectations</h2><p class="ket">Fed funds futures as of ${kb.zq_asof ? tglPendek(kb.zq_asof) : "–"}</p>` +
    `<div class="tile-baris">` +
      `<div class="tile"><div class="lab">Effective Fed Funds Rate</div><div class="hero">${f2(kb.effr)}%</div></div>` +
      `<div class="tile"><div class="lab">Implied Rate</div><div class="hero">${f2(kb.impl_ZQ)}%</div></div>` +
      `<div class="tile"><div class="lab">25 bp Hike Probability</div><div class="hero">${sah && kb.hike_prob != null ? f1(kb.hike_prob) + "%" : "n/a"}</div></div>` +
    `</div>`;
  g.append(k2);

  const NAMA = { effr: "EFFR", sofr: "SOFR", obfr: "OBFR", bgcr: "BGCR", tgcr: "TGCR" };
  const k3 = el("section", { class: "kartu" });
  const baris = (obj, fn) => Object.entries(obj).map(([k, v]) => `<tr><td>${esc(NAMA[k] || k.toUpperCase())}</td><td class="n">${fn(v)}</td></tr>`).join("");
  k3.innerHTML = `<h2>Reference Rates and Markets</h2>` +
    `<table><thead><tr><th>Series</th><th class="n">Value</th></tr></thead><tbody>` +
    baris(d.nyfed, (v) => (v == null ? "–" : f2(v) + "%")) +
    baris(d.futures, (v) => (v == null ? "–" : f2(v))) +
    baris(d.etf, (v) => (v == null ? "–" : f2(v))) +
    `</tbody></table>`;
  g.append(k3);

  const k4 = el("section", { class: "kartu lebar" });
  const ku = d.kurva;
  k4.innerHTML = `<h2>Treasury Yield Curve</h2><p class="ket">${tglPendek(ku.tanggal)} vs ${ku.tanggal_sebelum ? tglPendek(ku.tanggal_sebelum) : "–"}</p>` +
    `<div style="overflow-x:auto"><table><thead><tr><th>Tenor</th>${ku.nominal.map((r) => `<th class="n">${r.tenor}</th>`).join("")}</tr></thead><tbody>` +
    `<tr><td>Nominal</td>${ku.nominal.map((r) => `<td class="n">${f2(r.nilai)}</td>`).join("")}</tr>` +
    `<tr><td>1D change (bp)</td>${ku.nominal.map((r) => `<td class="n">${r.nilai == null || r.sebelum == null ? "–" : sg(Math.round((r.nilai - r.sebelum) * 100))}</td>`).join("")}</tr>` +
    `</tbody></table></div>` +
    `<table style="margin-top:10px"><thead><tr><th>Tenor</th>${ku.real.map((r) => `<th class="n">${r.tenor}</th>`).join("")}</tr></thead><tbody>` +
    `<tr><td>Real (TIPS)</td>${ku.real.map((r) => `<td class="n">${f2(r.nilai)}</td>`).join("")}</tr>` +
    `<tr><td>Breakeven</td>${ku.real.map((r) => `<td class="n">${f2(r.breakeven)}</td>`).join("")}</tr>` +
    `</tbody></table>`;
  g.append(k4);

  isi.append(g);
};
