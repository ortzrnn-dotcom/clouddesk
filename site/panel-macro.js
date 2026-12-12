// Panel Makro & bunga — membaca data/macro.json (pipelines/macrodesk/ringkas.py).
"use strict";

RENDER.macro = function (isi, d) {
  const g = el("div", { class: "grid" });
  const bp = (v, sat) => (v == null ? "–" : sat === "bp" ? sg(v) + " bp" : (v > 0 ? "+" : v < 0 ? "−" : "") + f0(Math.abs(v) * 100) + " bp");
  const nilai = (t) => (t.nilai == null ? "–" : t.satuan === "bp" ? f0(t.nilai) + " bp" : f2(t.nilai) + "%");

  // kartu angka utama
  const k1 = el("section", { class: "kartu lebar" });
  k1.innerHTML = `<h2>Bunga & ekspektasi inflasi AS</h2>` +
    `<p class="ket">Kurva Treasury per ${tglPendek(d.curve_date)} (T+0, terbit ±15.30 ET) · Δ dalam basis poin · persentil terhadap ±1 tahun bursa</p>` +
    `<div class="tile-baris">` + d.tiles.map((t) =>
      `<div class="tile"><div class="lab">${esc(t.label)}</div><div class="hero">${nilai(t)}</div>` +
      `<div class="dlt">1 hari ${bp(t.d1, t.satuan)} · 20 hari ${bp(t.d20, t.satuan)}</div>` +
      `<div class="dlt">persentil 1 th: ${t.persentil_1y == null ? "–" : f0(t.persentil_1y)}</div>` +
      `<div class="meter"><span style="width:${t.persentil_1y ?? 0}%"></span></div></div>`).join("") +
    `</div>`;
  g.append(k1);

  // grafik: satu seri per grafik, tidak ada sumbu ganda
  const seri = d.seri;
  const c1 = el("section", { class: "kartu" }, `<h2>Real yield 10Y · 1 tahun</h2><p class="ket">persen, harian</p>`);
  grafikGaris(c1, { x: seri.tanggal, y: seri.real_10Y, judul: "Real yield 10Y", satuan: "%", fmtY: f2 });
  const c2 = el("section", { class: "kartu" }, `<h2>Breakeven 10Y · 1 tahun</h2><p class="ket">nominal − real, persen</p>`);
  grafikGaris(c2, { x: seri.tanggal, y: seri.be_10Y, judul: "Breakeven 10Y", satuan: "%", fmtY: f2 });
  g.append(c1, c2);

  // kebijakan Fed
  const kb = d.kebijakan;
  const sah = kb.hike_prob_ok === 1;
  const k2 = el("section", { class: "kartu" });
  k2.innerHTML = `<h2>Kebijakan Fed (ZQ)</h2><p class="ket">Implied ZQ per ${kb.zq_asof ? tglPendek(kb.zq_asof) : "–"}</p>` +
    `<div class="tile-baris">` +
      `<div class="tile"><div class="lab">EFFR</div><div class="hero">${f2(kb.effr)}%</div></div>` +
      `<div class="tile"><div class="lab">Implied ZQ</div><div class="hero">${f2(kb.impl_ZQ)}%</div></div>` +
      `<div class="tile"><div class="lab">Peluang naik 25 bp</div>` +
        `<div class="hero" style="${sah ? "" : "color:var(--text-secondary)"}">${kb.hike_prob == null ? "–" : f1(kb.hike_prob) + "%"}</div>` +
        `<div class="dlt"><span class="ikon" style="color:var(${sah ? "--good" : "--warning"})">${sah ? "●" : "▲"}</span> ${sah ? "sah" : "TIDAK SAH — jangan dipakai"}</div></div>` +
    `</div>` +
    (sah ? "" : `<p class="ket" style="margin:0">${esc(kb.hike_prob_note || "")}</p>`);
  g.append(k2);

  // NY Fed + futures/ETF
  const k3 = el("section", { class: "kartu" });
  const baris = (obj, fn) => Object.entries(obj).map(([k, v]) => `<tr><td>${esc(k.toUpperCase())}</td><td class="n">${fn(v)}</td></tr>`).join("");
  k3.innerHTML = `<h2>Suku bunga acuan & pasar</h2><p class="ket">NY Fed (fixing T+1) · futures CME & ETF (Yahoo, harga terakhir)</p>` +
    `<table><thead><tr><th>Seri</th><th class="n">Nilai</th></tr></thead><tbody>` +
    baris(d.nyfed, (v) => (v == null ? "–" : f2(v) + "%")) +
    baris(d.futures, (v) => (v == null ? "–" : f2(v))) +
    baris(d.etf, (v) => (v == null ? "–" : f2(v))) +
    `</tbody></table>`;
  g.append(k3);

  // kurva hari ini vs kemarin
  const k4 = el("section", { class: "kartu lebar" });
  const ku = d.kurva;
  k4.innerHTML = `<h2>Kurva Treasury</h2><p class="ket">${tglPendek(ku.tanggal)} vs ${ku.tanggal_sebelum ? tglPendek(ku.tanggal_sebelum) : "–"}</p>` +
    `<div style="overflow-x:auto"><table><thead><tr><th>Tenor</th>${ku.nominal.map((r) => `<th class="n">${r.tenor}</th>`).join("")}</tr></thead><tbody>` +
    `<tr><td>Nominal</td>${ku.nominal.map((r) => `<td class="n">${f2(r.nilai)}</td>`).join("")}</tr>` +
    `<tr><td>Δ 1 hari (bp)</td>${ku.nominal.map((r) => `<td class="n">${r.nilai == null || r.sebelum == null ? "–" : sg(Math.round((r.nilai - r.sebelum) * 100))}</td>`).join("")}</tr>` +
    `</tbody></table></div>` +
    `<table style="margin-top:10px"><thead><tr><th>Tenor</th>${ku.real.map((r) => `<th class="n">${r.tenor}</th>`).join("")}</tr></thead><tbody>` +
    `<tr><td>Real (TIPS)</td>${ku.real.map((r) => `<td class="n">${f2(r.nilai)}</td>`).join("")}</tr>` +
    `<tr><td>Breakeven</td>${ku.real.map((r) => `<td class="n">${f2(r.breakeven)}</td>`).join("")}</tr>` +
    `</tbody></table>`;
  g.append(k4);

  const salah = Object.keys(d.errors || {});
  const cat = el("section", { class: "kartu lebar" }, `<p class="ket" style="margin:0">${esc(d.catatan)} Sumber: ${esc(d.sumber)} · dibuat ${jamWIB(d.dibuat_utc)}.` +
    (salah.length ? ` <b style="color:var(--critical)">Sumber gagal: ${esc(salah.join(", "))}</b>` : "") + `</p>`);
  g.append(cat);
  isi.append(g);
};
