// Panel Ringkasan — satu layar dari semua JSON lain; tidak punya data sendiri. Angka saja, tanpa sinyal.
"use strict";

RENDER.ringkasan = function (isi, _d, k) {
  const { hasil, runs, PANEL } = k;
  const D = (id) => hasil[id] && hasil[id].data;
  const g = el("div", { class: "grid" });
  const tanda = (v) => (v > 0 ? "+" : v < 0 ? "−" : "");
  const pct = (v) => (v == null ? "–" : tanda(v) + f2(Math.abs(v)) + "%");
  const bp = (v) => (v == null ? "–" : tanda(v) + f0(Math.abs(v)) + " bp");
  const hariWIB = (w) => new Date(w.replace(" ", "T") + ":00+07:00").toLocaleDateString("id-ID", { weekday: "short", day: "numeric", month: "short", timeZone: "Asia/Jakarta" });
  const tile = (id, lab, hero, dlt) => `<a class="tile" href="#${id}" style="color:inherit;text-decoration:none"><div class="lab">${lab}</div><div class="hero">${hero}</div><div class="dlt">${dlt}</div></a>`;

  // angka utama
  const t = [];
  const harga = D("harga"), macro = D("macro"), econ = D("econ"), fomc = D("fomc"), cot = D("cot");
  if (harga) {
    const a = Object.fromEntries(harga.aset.map((x) => [x.sym, x]));
    if (a["GC=F"]) t.push(tile("harga", "Emas GC=F · " + tglPendek(a["GC=F"].tanggal), f1(a["GC=F"].nilai), `1 hari ${pct(a["GC=F"].d1)} · 5 hari ${pct(a["GC=F"].d5)}`));
    if (a["DX-Y.NYB"]) t.push(tile("harga", "DXY", f2(a["DX-Y.NYB"].nilai), `1 hari ${pct(a["DX-Y.NYB"].d1)} · 5 hari ${pct(a["DX-Y.NYB"].d5)}`));
  }
  if (macro) {
    for (const kunci of ["real_10Y", "be_10Y", "nom_10Y"]) {
      const x = macro.tiles.find((y) => y.kunci === kunci);
      if (x) t.push(tile("macro", esc(x.label), f2(x.nilai) + "%", `1 hari ${bp(x.d1 == null ? null : x.d1 * 100)} · persentil 1 th ${x.persentil_1y == null ? "–" : f0(x.persentil_1y)}`));
    }
  }
  if (fomc && fomc.terbaru) {
    const b = fomc.berikut;
    t.push(tile("fomc", "Fed funds", `${f2(fomc.terbaru.bawah)}–${f2(fomc.terbaru.atas)}%`,
      b ? `rapat berikut ${hariWIB(b.wib)} · ${b.hari_lagi} hari lagi` : "rapat berikut belum terjadwal"));
  }
  if (econ) {
    const x = econ.inflasi.find((y) => y.nama === "PCE inti");
    if (x) t.push(tile("econ", "PCE inti YoY · " + x.periode, f2(x.yoy) + "%", `bulan sebelumnya ${x.yoy_sebelum == null ? "–" : f2(x.yoy_sebelum) + "%"}`));
  }
  if (cot && cot.laporan.disagg_combined) {
    const L = cot.laporan.disagg_combined, mm = L.tabel[0];
    t.push(tile("cot", "Managed money net · " + tglPendek(L.report_date), sg(mm.net), `w/w ${sg(mm.chg_net)} · COT index 3 th ${f1(L.index_3y)}`));
  }
  const k1 = el("section", { class: "kartu lebar" });
  k1.innerHTML = `<h2>Angka utama</h2><p class="ket">Klik kotak untuk membuka tab asalnya · data terakhir dari tiap pipeline, bukan harga real-time</p><div class="tile-baris">${t.join("")}</div>`;
  g.append(k1);

  // peta live: embed resmi yang mengizinkan dipasang di situs lain. MarineTraffic dan PlaneFinder
  // menolak dipasang (X-Frame-Options SAMEORIGIN), jadi diganti VesselFinder dan adsb.lol;
  // tautan ke situs aslinya tetap ada. loading=lazy: peta baru dimuat saat terlihat.
  const ra = encodeURIComponent(location.href.split("#")[0]);
  const PETA = [
    { judul: "Kapal · AIS live (Teluk Persia–Selat Hormuz–Teluk Oman)", sumber: "VesselFinder (embed resmi)", h: 400,
      src: `https://www.vesselfinder.com/aismap?zoom=6&lat=26.5&lon=56.3&width=100%25&height=400&names=false&track=false&fleet=false&fleet_name=false&fleet_hide_old_positions=false&clicktoact=false&store_pos=false&ra=${ra}`,
      asli: ["MarineTraffic", "https://www.marinetraffic.com/en/ais/home/centerx:56.3/centery:26.6/zoom:7"] },
    { judul: "Pesawat · ADS-B live (Iran dan Teluk Persia)", sumber: "adsb.lol, data ADS-B terbuka", h: 400,
      src: "https://globe.adsb.lol/?lat=29&lon=54&zoom=5",
      asli: ["PlaneFinder", "https://planefinder.net/"] },
    { judul: "Ombak · Selat Hormuz–Teluk Oman", sumber: "Windy (embed resmi, model ECMWF)", h: 420, lebar: true,
      src: "https://embed.windy.com/embed2.html?lat=26.6&lon=56.3&detailLat=26.6&detailLon=56.3&zoom=6&level=surface&overlay=waves&product=ecmwfWaves&menu=&message=true&marker=&calendar=now&pressure=&type=map&location=coordinates&detail=&metricWind=kt&metricTemp=%C2%B0C&radarRange=-1",
      asli: ["Windy", "https://www.windy.com/-Waves-waves?waves,26.6,56.3,6"] },
    { judul: "Iklim titik 27,35° U 55,20° T (Hormozgan, Iran, dekat Selat Hormuz)", sumber: "climate-maps.com · rata-rata iklim 1981–2010 dan proyeksi, bukan live", h: 560, lebar: true, cuaca: true,
      src: "https://climate-maps.com/en/climate/point/27.3501/55.2012",
      asli: ["climate-maps", "https://climate-maps.com/en/climate/point/27.3501/55.2012"] },
  ];
  const kp = el("section", { class: "kartu lebar" });
  kp.innerHTML = `<h2>Peta live · Selat Hormuz dan Iran</h2><p class="ket">Peta berjalan langsung dari situs sumbernya di dalam dashboard (geser/zoom bisa) · MarineTraffic dan PlaneFinder tidak mengizinkan dipasang di situs lain, jadi dipakai sumber setara; tombol ↗ membuka situs aslinya</p>` +
    `<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:12px">` +
    PETA.map((p) => `<figure style="margin:0${p.lebar ? ";grid-column:1/-1" : ""}"><figcaption style="display:flex;justify-content:space-between;gap:8px;align-items:baseline;margin:0 0 6px">` +
      `<span><b>${esc(p.judul)}</b><br><small style="color:var(--text-secondary)">${esc(p.sumber)}</small>` +
      (p.cuaca ? `<br><small class="cuaca-titik" style="color:var(--text-primary)">Cuaca sekarang: memuat…</small>` : "") + `</span>` +
      `<a href="${esc(p.asli[1])}" target="_blank" rel="noopener" style="color:var(--text-secondary);white-space:nowrap;font-size:12px">${esc(p.asli[0])} ↗</a></figcaption>` +
      `<iframe src="${esc(p.src)}" title="${esc(p.judul)}" loading="lazy" referrerpolicy="no-referrer-when-downgrade" style="width:100%;height:${p.h}px;border:0;border-radius:6px;background:var(--surface-2)"></iframe></figure>`).join("") +
    `</div>`;
  g.append(kp);
  // cuaca live di titik iklim: Open-Meteo (gratis, tanpa kunci, CORS terbuka), dibaca di browser
  const ARAH = ["U", "TL", "T", "Tg", "S", "BD", "B", "BL"];
  fetch("https://api.open-meteo.com/v1/forecast?latitude=27.3501&longitude=55.2012&current=temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m,wind_gusts_10m&timezone=UTC")
    .then((r) => (r.ok ? r.json() : Promise.reject(r.status)))
    .then((j) => {
      const c = j.current, sel = kp.querySelector(".cuaca-titik");
      if (!c || !sel) return;
      sel.textContent = `Cuaca sekarang (Open-Meteo, ${jamWIB(c.time + "Z")}): ${f1(c.temperature_2m)} °C · kelembapan ${f0(c.relative_humidity_2m)}% · ` +
        `angin ${f0(c.wind_speed_10m)} km/j dari ${ARAH[Math.round(c.wind_direction_10m / 45) % 8]}, hembusan ${f0(c.wind_gusts_10m)} km/j`;
    })
    .catch(() => { const sel = kp.querySelector(".cuaca-titik"); if (sel) sel.textContent = "Cuaca sekarang: Open-Meteo tidak terbaca"; });

  // agenda 7 hari
  const kini = new Date(), batas = new Date(kini.getTime() + 7 * 864e5);
  const agenda = [];
  if (econ) for (const r of econ.kalender) {
    const w = r.wib ? new Date(r.wib.replace(" ", "T") + ":00+07:00") : new Date(r.tanggal + "T12:00:00+07:00");
    if (w >= new Date(kini.getTime() - 3 * 36e5) && w <= batas) agenda.push({ w, wib: r.wib, acara: r.acara, sumber: r.sumber, kepastian: r.kepastian, catatan: r.catatan });
  }
  if (fomc && fomc.berikut) {
    const w = new Date(fomc.berikut.wib.replace(" ", "T") + ":00+07:00");
    if (w <= batas) agenda.push({ w, wib: fomc.berikut.wib, acara: "Keputusan FOMC" + (fomc.berikut.sep ? " + SEP" : ""), sumber: "Fed", kepastian: "exact" });
  }
  if (fomc && fomc.terbaru && fomc.terbaru.notulen_perkiraan) {
    const w = new Date(fomc.terbaru.notulen_perkiraan.replace(" ", "T") + ":00+07:00");
    if (w >= kini && w <= batas) agenda.push({ w, wib: fomc.terbaru.notulen_perkiraan, acara: "Notulen FOMC", sumber: "Fed", kepastian: "computed" });
  }
  agenda.sort((a, b) => a.w - b.w);
  const KP = { exact: ["●", "pasti", "--good"], computed: ["◐", "dihitung", "--text-secondary"], estimated: ["○", "perkiraan", "--warning"] };
  const k2 = el("section", { class: "kartu" });
  k2.innerHTML = `<h2>Agenda 7 hari</h2><p class="ket">Jam WIB · ○ perkiraan wajib dicek ke situs resmi</p>` +
    (agenda.length ? `<table><tbody>` + agenda.map((a) => { const s = KP[a.kepastian] || ["?", a.kepastian, "--text-secondary"];
      return `<tr><td style="white-space:nowrap">${a.wib ? hariWIB(a.wib) + " " + a.wib.slice(11) : "–"}</td><td>${esc(a.acara)}${a.catatan ? `<br><small style="color:var(--warning)">${esc(a.catatan)}</small>` : ""}</td>` +
        `<td style="white-space:nowrap"><span class="ikon" style="color:var(${s[2]})">${s[0]}</span> ${s[1]}</td></tr>`; }).join("") + `</tbody></table>`
      : `<p class="kosong">Tidak ada rilis terjadwal 7 hari ke depan.</p>`);
  g.append(k2);

  // status pipeline
  const HASIL = { success: "sukses", failure: "gagal", cancelled: "dibatalkan", timed_out: "waktu habis", skipped: "dilewati" };
  const k3 = el("section", { class: "kartu" });
  k3.innerHTML = `<h2>Status pipeline</h2><p class="ket">Run terakhir dari GitHub Actions${runs ? "" : " (tidak terbaca — batas API publik)"} · masalah juga dikirim lewat issue "jaga"</p><table><tbody>` +
    PANEL.filter((p) => p.file).map((p) => {
      const h = hasil[p.id], run = runs && runs[p.wf];
      if (!h || h.err) return `<tr><td><a href="#${p.id}" style="color:inherit">${esc(p.nama)}</a></td><td colspan="2"><span class="ikon" style="color:var(--critical)">✕</span> data gagal dimuat</td></tr>`;
      const s = statusPanel(p, h.data, run);
      const warna = s.kelas === "gagal" ? "--critical" : s.kelas === "basi" ? "--warning" : "--good";
      return `<tr><td><a href="#${p.id}" style="color:inherit">${esc(p.nama)}</a><br><small style="color:var(--text-secondary)">data ${jamWIB(h.data.dibuat_utc)}</small></td>` +
        `<td><span class="ikon" style="color:var(${warna})">${s.ikon}</span> ${s.masalah.length ? esc(s.masalah.join(", ")) : "baik"}` +
        (s.err.length ? `<br><small style="color:var(--text-secondary)">${esc(s.err.join("; ").slice(0, 160))}</small>` : "") + `</td>` +
        `<td style="white-space:nowrap">${run ? `<a href="${esc(run.url)}" target="_blank" rel="noopener" style="color:inherit;text-decoration-color:var(--text-secondary)">${HASIL[run.hasil] || esc(run.hasil)}</a><br><small style="color:var(--text-secondary)">${jamWIB(run.waktu)}</small>` : "–"}</td></tr>`;
    }).join("") + `</tbody></table>`;
  g.append(k3);

  isi.append(g);
};
