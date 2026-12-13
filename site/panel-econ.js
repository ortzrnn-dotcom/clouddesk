// Panel Data ekonomi — membaca data/econ.json (pipelines/econ/ringkas.py).
"use strict";

RENDER.econ = function (isi, d) {
  const g = el("div", { class: "grid" });
  const pct = (v) => (v == null ? "–" : f2(v) + "%");
  const bln = (p) => new Date(p.slice(0, 7) + "-01T00:00:00Z").toLocaleDateString("id-ID", { month: "short", year: "numeric", timeZone: "UTC" });
  const hari = (s) => new Date(s.slice(0, 10) + "T00:00:00Z").toLocaleDateString("id-ID", { weekday: "short", day: "numeric", month: "short", timeZone: "UTC" });

  // inflasi
  const k1 = el("section", { class: "kartu lebar" });
  k1.innerHTML = `<h2>Inflasi AS</h2><p class="ket">YoY dari seri tanpa penyesuaian musim · m/m dari seri disesuaikan musim · "–" = bulan pembanding tidak terbit</p>` +
    `<div style="overflow-x:auto"><table><thead><tr><th>Ukuran</th><th>Periode</th><th class="n">YoY</th><th class="n">YoY bulan lalu</th><th class="n">m/m</th><th>Sumber</th></tr></thead><tbody>` +
    d.inflasi.map((r) => `<tr><td>${esc(r.nama)}</td><td>${bln(r.periode)}</td><td class="n"><b>${pct(r.yoy)}</b></td><td class="n">${pct(r.yoy_sebelum)}</td><td class="n">${pct(r.mom)}</td><td>${esc(r.sumber)}</td></tr>`).join("") +
    `</tbody></table></div>`;
  g.append(k1);

  // tenaga kerja + dolar
  const k2 = el("section", { class: "kartu lebar" });
  const fk = (r) => (r.nilai == null ? "–" : r.satuan === "%" ? f2(r.nilai) + "%" : sg(r.nilai) + " " + r.satuan);
  k2.innerHTML = `<h2>Tenaga kerja & dolar</h2><p class="ket">BLS (Employment Situation) · DXY dari Yahoo, Δ terhadap ±20 hari bursa lalu</p>` +
    `<div class="tile-baris">` +
    d.kerja.map((r) => `<div class="tile"><div class="lab">${esc(r.nama)}</div><div class="hero">${fk(r)}</div>` +
      `<div class="dlt">${bln(r.periode)}${r.ubah == null ? "" : " · " + (r.ubah > 0 ? "+" : r.ubah < 0 ? "−" : "") + f2(Math.abs(r.ubah)) + " " + esc(r.ubah_satuan)}</div></div>`).join("") +
    (d.dxy ? `<div class="tile"><div class="lab">DXY</div><div class="hero">${f2(d.dxy.nilai)}</div><div class="dlt">${tglPendek(d.dxy.tanggal)} · 20 hari ${(d.dxy.ubah_20h > 0 ? "+" : d.dxy.ubah_20h < 0 ? "−" : "") + f2(Math.abs(d.dxy.ubah_20h))}</div></div>` : "") +
    `</div>`;
  g.append(k2);

  // grafik
  const s = d.seri;
  const c1 = el("section", { class: "kartu" }, `<h2>PCE inti · YoY</h2><p class="ket">persen, bulanan · ukuran inflasi yang dipakai Fed</p>`);
  grafikGaris(c1, { x: s.core_pce_yoy.tanggal, y: s.core_pce_yoy.nilai, judul: "PCE inti YoY", satuan: "%", fmtY: f2 });
  const c2 = el("section", { class: "kartu" }, `<h2>Ekspektasi inflasi 5y5y · 1 tahun</h2><p class="ket">persen, harian (FRED T5YIFR)</p>`);
  grafikGaris(c2, { x: s.fwd_5y5y.tanggal, y: s.fwd_5y5y.nilai, judul: "5y5y forward", satuan: "%", fmtY: f2 });
  g.append(c1, c2);

  // kalender
  const tanda = { exact: ["●", "pasti", "--good"], computed: ["◐", "dihitung", "--text-secondary"], estimated: ["○", "perkiraan", "--warning"] };
  const k3 = el("section", { class: "kartu lebar" });
  k3.innerHTML = `<h2>Kalender rilis · 3 minggu</h2><p class="ket">Jam dalam WIB (dikonversi dari waktu New York). Baris "perkiraan" wajib dicek ke situs resmi sebelum dipakai.` +
    (d.kalender_dibuang && d.kalender_dibuang.length ? ` Dibuang karena datanya sudah terbit: ${esc(d.kalender_dibuang.join(", "))}.` : "") + `</p>` +
    (d.kalender.length ? `<div style="overflow-x:auto"><table><thead><tr><th>Hari</th><th>WIB</th><th>Rilis</th><th>Sumber</th><th>Kepastian</th></tr></thead><tbody>` +
      d.kalender.map((r) => { const t = tanda[r.kepastian] || ["?", r.kepastian, "--text-secondary"];
        return `<tr><td>${r.wib ? hari(r.wib) : hari(r.tanggal)}</td><td class="n">${r.wib ? r.wib.slice(11) : "–"}</td><td>${esc(r.acara)}${r.catatan ? `<br><small style="color:var(--warning)">${esc(r.catatan)}</small>` : ""}</td>` +
          `<td>${esc(r.sumber)}</td><td><span class="ikon" style="color:var(${t[2]})">${t[0]}</span> ${t[1]}</td></tr>`; }).join("") +
      `</tbody></table></div>` : `<p class="kosong">Tidak ada rilis terjadwal dalam 3 minggu.</p>`);
  g.append(k3);

  // indikator FRED
  const fmtInd = (r) => r.sid === "WALCL" ? f2(r.nilai / 1e6) + " T$" : r.sid === "ICSA" ? f0(r.nilai / 1000) + " rb"
    : r.sid === "RRPONTSYD" ? f2(r.nilai) + " M$" : r.satuan === "%" ? f2(r.nilai) + "%" : f2(r.nilai);
  const fmtUbah = (r) => r.ubah == null ? "–" : r.sid === "WALCL" ? sg(r.ubah / 1000) + " M$" : r.sid === "ICSA" ? sg(r.ubah / 1000) + " rb"
    : r.sid === "RRPONTSYD" ? (r.ubah > 0 ? "+" : r.ubah < 0 ? "−" : "") + f2(Math.abs(r.ubah)) + " M$"
    : r.satuan === "%" ? sg(Math.round(r.ubah * 100)) + " bp" : (r.ubah > 0 ? "+" : r.ubah < 0 ? "−" : "") + f2(Math.abs(r.ubah));
  const k4 = el("section", { class: "kartu lebar" });
  k4.innerHTML = `<h2>Ekspektasi, kredit, likuiditas (FRED)</h2>` +
    (d.fred_aktif || d.indikator.length
      ? `<p class="ket">${d.fred_sumber === "csv" ? "Lewat CSV publik FRED (tanpa kunci API; tanggal rilis di kalender tetap perkiraan) · " : "Lewat API FRED · "}Δ terhadap observasi sebelumnya · persentil terhadap riwayat yang ditarik (harian ±1 tahun, mingguan ±2 tahun, bulanan 3 tahun) · T$ = triliun dolar, M$ = miliar dolar</p>` +
        `<div style="overflow-x:auto"><table><thead><tr><th>Seri</th><th>Per</th><th class="n">Nilai</th><th class="n">Δ</th><th class="n">Persentil</th></tr></thead><tbody>` +
        d.indikator.map((r) => `<tr><td>${esc(r.nama)} <small style="color:var(--text-secondary)">${r.sid}</small></td><td>${tglPendek(r.tanggal)}</td><td class="n">${fmtInd(r)}</td><td class="n">${fmtUbah(r)}</td><td class="n">${r.persentil == null ? "–" : f0(r.persentil)}</td></tr>`).join("") +
        `</tbody></table></div>`
      : `<p class="ket"><span class="ikon" style="color:var(--warning)">▲</span> Kunci FRED belum dipasang di GitHub Secrets — PCE, ekspektasi inflasi, kredit, dan likuiditas belum ditarik.</p>`);
  g.append(k4);

  // Fed + rilis baru
  const k5 = el("section", { class: "kartu lebar" });
  k5.innerHTML = `<h2>Federal Reserve terbaru</h2><p class="ket">RSS resmi federalreserve.gov · jam WIB</p>` +
    `<table><tbody>` + d.berita.map((b) => `<tr><td style="white-space:nowrap">${jamWIB(b.utc)}</td><td><a href="${esc(b.link)}" target="_blank" rel="noopener" style="color:inherit;text-decoration-color:var(--text-secondary)">${esc(b.judul)}</a>` +
      `${b.jenis === "pidato" ? ' <small style="color:var(--text-secondary)">pidato</small>' : ""}</td></tr>`).join("") + `</tbody></table>` +
    (d.rilis_baru.length ? `<h2 style="margin-top:14px">Rilis baru terdeteksi · 14 hari</h2><table><tbody>` +
      d.rilis_baru.map((r) => `<tr><td style="white-space:nowrap">${jamWIB(r.utc)}</td><td>${esc(r.teks)}</td></tr>`).join("") + `</tbody></table>` : "");
  g.append(k5);

  const cat = el("section", { class: "kartu lebar" }, `<p class="ket" style="margin:0">${esc(d.catatan)} Sumber: ${esc(d.sumber)} · dibuat ${jamWIB(d.dibuat_utc)}.` +
    (d.errors.length ? ` <b style="color:var(--critical)">Gagal: ${esc(d.errors.join("; "))}</b>` : "") + `</p>`);
  g.append(cat);
  isi.append(g);
};
