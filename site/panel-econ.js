// Economic Data: reads data/econ.json (pipelines/econ/ringkas.py).
"use strict";

RENDER.econ = function (isi, d) {
  const g = el("div", { class: "grid" });
  const pct = (v) => (v == null ? "–" : f2(v) + "%");
  const bln = (p) => new Date(p.slice(0, 7) + "-01T00:00:00Z").toLocaleDateString("en-GB", { month: "short", year: "numeric", timeZone: "UTC" });
  const hari = (s) => new Date(s.slice(0, 10) + "T00:00:00Z").toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short", timeZone: "UTC" });
  const tanda = (v) => (v > 0 ? "+" : v < 0 ? "−" : "");

  const k1 = el("section", { class: "kartu lebar" });
  k1.innerHTML = `<h2>U.S. Inflation</h2>` +
    `<div style="overflow-x:auto"><table><thead><tr><th>Measure</th><th>Period</th><th class="n">YoY</th><th class="n">Prior YoY</th><th class="n">MoM</th><th>Source</th></tr></thead><tbody>` +
    d.inflasi.map((r) => `<tr><td>${esc(T(r.nama))}</td><td>${bln(r.periode)}</td><td class="n"><b>${pct(r.yoy)}</b></td><td class="n">${pct(r.yoy_sebelum)}</td><td class="n">${pct(r.mom)}</td><td>${esc(r.sumber)}</td></tr>`).join("") +
    `</tbody></table></div>`;
  g.append(k1);

  const k2 = el("section", { class: "kartu lebar" });
  const fk = (r) => (r.nilai == null ? "–" : r.satuan === "%" ? f2(r.nilai) + "%" : sg(r.nilai) + (T(r.satuan) === "K" ? "K" : T(r.satuan) ? " " + T(r.satuan) : ""));
  k2.innerHTML = `<h2>Labor Market and Dollar</h2>` +
    `<div class="tile-baris">` +
    d.kerja.map((r) => `<div class="tile"><div class="lab">${esc(T(r.nama))}</div><div class="hero">${fk(r)}</div>` +
      `<div class="dlt">${bln(r.periode)}${r.ubah == null ? "" : " · " + tanda(r.ubah) + f2(Math.abs(r.ubah)) + " " + esc(T(r.ubah_satuan))}</div></div>`).join("") +
    (d.dxy ? `<div class="tile"><div class="lab">U.S. Dollar Index</div><div class="hero">${f2(d.dxy.nilai)}</div><div class="dlt">${tglPendek(d.dxy.tanggal)} · 20D ${tanda(d.dxy.ubah_20h) + f2(Math.abs(d.dxy.ubah_20h))}</div></div>` : "") +
    `</div>`;
  g.append(k2);

  const s = d.seri;
  const c1 = el("section", { class: "kartu" }, `<h2>Core PCE Inflation (YoY)</h2>`);
  grafikGaris(c1, { x: s.core_pce_yoy.tanggal, y: s.core_pce_yoy.nilai, judul: "Core PCE YoY", satuan: "%", fmtY: f2 });
  const c2 = el("section", { class: "kartu" }, `<h2>5y5y Forward Inflation Expectation · 1 Year</h2>`);
  grafikGaris(c2, { x: s.fwd_5y5y.tanggal, y: s.fwd_5y5y.nilai, judul: "5y5y forward", satuan: "%", fmtY: f2 });
  g.append(c1, c2);

  const STATUS = { exact: "Confirmed", computed: "Scheduled", estimated: "Tentative" };
  const k3 = el("section", { class: "kartu lebar" });
  k3.innerHTML = `<h2>Release Calendar · Next 3 Weeks</h2>` +
    (d.kalender.length ? `<div style="overflow-x:auto"><table><thead><tr><th>Date</th><th>Time</th><th>Release</th><th>Source</th><th>Status</th></tr></thead><tbody>` +
      d.kalender.map((r) => `<tr><td>${r.wib ? hari(r.wib) : hari(r.tanggal)}</td><td class="n">${r.wib ? r.wib.slice(11) : "–"}</td>` +
        `<td>${esc(r.acara)}${r.catatan ? `<br><small style="color:var(--warning)">${esc(T(r.catatan))}</small>` : ""}</td>` +
        `<td>${esc(r.sumber)}</td><td>${STATUS[r.kepastian] || esc(r.kepastian)}</td></tr>`).join("") +
      `</tbody></table></div>` : `<p class="kosong">No scheduled releases in the next 3 weeks.</p>`);
  g.append(k3);

  const fmtInd = (r) => r.sid === "WALCL" ? "$" + f2(r.nilai / 1e6) + "T" : r.sid === "ICSA" ? f0(r.nilai / 1000) + "K"
    : r.sid === "RRPONTSYD" ? "$" + f2(r.nilai) + "B" : r.satuan === "%" ? f2(r.nilai) + "%" : f2(r.nilai);
  const fmtUbah = (r) => r.ubah == null ? "–" : r.sid === "WALCL" ? tanda(r.ubah) + "$" + f0(Math.abs(r.ubah) / 1000) + "B" : r.sid === "ICSA" ? sg(r.ubah / 1000) + "K"
    : r.sid === "RRPONTSYD" ? tanda(r.ubah) + "$" + f2(Math.abs(r.ubah)) + "B"
    : r.satuan === "%" ? sg(Math.round(r.ubah * 100)) + " bp" : tanda(r.ubah) + f2(Math.abs(r.ubah));
  if (d.indikator.length) {
    const k4 = el("section", { class: "kartu lebar" });
    k4.innerHTML = `<h2>Expectations, Credit and Liquidity</h2>` +
      `<div style="overflow-x:auto"><table><thead><tr><th>Series</th><th>As of</th><th class="n">Value</th><th class="n">Change</th><th class="n">Percentile</th></tr></thead><tbody>` +
      d.indikator.map((r) => `<tr><td>${esc(T(r.nama))} <small style="color:var(--text-secondary)">${r.sid}</small></td><td>${tglPendek(r.tanggal)}</td><td class="n">${fmtInd(r)}</td><td class="n">${fmtUbah(r)}</td><td class="n">${r.persentil == null ? "–" : f0(r.persentil)}</td></tr>`).join("") +
      `</tbody></table></div>`;
    g.append(k4);
  }

  const k5 = el("section", { class: "kartu lebar" });
  k5.innerHTML = `<h2>Federal Reserve · Latest</h2>` +
    `<table><tbody>` + d.berita.map((b) => `<tr><td style="white-space:nowrap">${jamWIB(b.utc)}</td><td><a href="${esc(b.link)}" target="_blank" rel="noopener" style="color:inherit;text-decoration-color:var(--text-secondary)">${esc(b.judul)}</a>` +
      `${b.jenis === "pidato" ? ' <small style="color:var(--text-secondary)">Speech</small>' : ""}</td></tr>`).join("") + `</tbody></table>`;
  g.append(k5);

  isi.append(g);
};
