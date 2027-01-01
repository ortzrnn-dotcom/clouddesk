// Overview: key figures from the other panels, live maps and the next 7 days. No data of its own.
"use strict";

RENDER.ringkasan = function (isi, _d, k) {
  const { hasil } = k;
  const D = (id) => hasil[id] && hasil[id].data;
  const g = el("div", { class: "grid" });
  const tanda = (v) => (v > 0 ? "+" : v < 0 ? "−" : "");
  const pct = (v) => (v == null ? "–" : tanda(v) + f2(Math.abs(v)) + "%");
  const bp = (v) => (v == null ? "–" : tanda(v) + f0(Math.abs(v)) + " bp");
  const hariWIB = (w) => new Date(w.replace(" ", "T") + ":00+07:00").toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short", timeZone: "Asia/Jakarta" });
  const bln = (p) => new Date(p.slice(0, 7) + "-01T00:00:00Z").toLocaleDateString("en-GB", { month: "short", year: "numeric", timeZone: "UTC" });
  const tile = (id, lab, hero, dlt) => `<a class="tile" href="#${id}" style="color:inherit;text-decoration:none"><div class="lab">${lab}</div><div class="hero">${hero}</div><div class="dlt">${dlt}</div></a>`;

  // key figures
  const t = [];
  const harga = D("harga"), macro = D("macro"), econ = D("econ"), fomc = D("fomc"), cot = D("cot");
  if (harga) {
    const a = Object.fromEntries(harga.aset.map((x) => [x.sym, x]));
    if (a["GC=F"]) t.push(tile("harga", "Gold (GC=F)", f1(a["GC=F"].nilai), `1D ${pct(a["GC=F"].d1)} · 5D ${pct(a["GC=F"].d5)}`));
    if (a["DX-Y.NYB"]) t.push(tile("harga", "U.S. Dollar Index", f2(a["DX-Y.NYB"].nilai), `1D ${pct(a["DX-Y.NYB"].d1)} · 5D ${pct(a["DX-Y.NYB"].d5)}`));
  }
  if (macro) {
    for (const kunci of ["real_10Y", "be_10Y", "nom_10Y"]) {
      const x = macro.tiles.find((y) => y.kunci === kunci);
      if (x) t.push(tile("macro", esc(T(x.label)), f2(x.nilai) + "%", `1D ${bp(x.d1 == null ? null : x.d1 * 100)}`));
    }
  }
  if (fomc && fomc.terbaru) {
    const b = fomc.berikut;
    t.push(tile("fomc", "Fed Funds Target", `${f2(fomc.terbaru.bawah)}–${f2(fomc.terbaru.atas)}%`,
      b ? `Next meeting ${hariWIB(b.wib)}` : "Next meeting TBA"));
  }
  if (econ) {
    const x = econ.inflasi.find((y) => y.nama === "PCE inti");
    if (x) t.push(tile("econ", "Core PCE (YoY)", f2(x.yoy) + "%", bln(x.periode)));
  }
  if (cot && cot.laporan.disagg_combined) {
    const L = cot.laporan.disagg_combined, mm = L.tabel[0];
    t.push(tile("cot", "Gold · Managed Money Net", sg(mm.net), `${sg(mm.chg_net)} vs prior report`));
  }
  const k1 = el("section", { class: "kartu lebar" });
  k1.innerHTML = `<h2>Key Figures</h2><div class="tile-baris">${t.join("")}</div>`;
  g.append(k1);

  // live maps: official embeds that allow framing (MarineTraffic and PlaneFinder refuse it).
  const ra = encodeURIComponent(location.href.split("#")[0]);
  const tinggiPeta = Math.min(900, Math.max(400, Math.round(innerHeight * 0.52)));  // matches CSS .peta-grid iframe
  const PETA = [
    { judul: "Vessel Traffic · Persian Gulf, Strait of Hormuz, Gulf of Oman", sumber: "VesselFinder",
      src: `https://www.vesselfinder.com/aismap?zoom=6&lat=26.5&lon=56.3&width=100%25&height=${tinggiPeta}&names=false&track=false&fleet=false&fleet_name=false&fleet_hide_old_positions=false&clicktoact=false&store_pos=false&ra=${ra}`,
      asli: ["MarineTraffic", "https://www.marinetraffic.com/en/ais/home/centerx:56.3/centery:26.6/zoom:7"] },
    { judul: "Air Traffic · Iran and the Persian Gulf", sumber: "adsb.lol",
      src: "https://globe.adsb.lol/?lat=29&lon=54&zoom=5",
      asli: ["PlaneFinder", "https://planefinder.net/"] },
    { judul: "Waves · Strait of Hormuz and Gulf of Oman", sumber: "Windy (ECMWF)", lebar: true,
      src: "https://embed.windy.com/embed2.html?lat=26.6&lon=56.3&detailLat=26.6&detailLon=56.3&zoom=6&level=surface&overlay=waves&product=ecmwfWaves&menu=&message=true&marker=&calendar=now&pressure=&type=map&location=coordinates&detail=&metricWind=kt&metricTemp=%C2%B0C&radarRange=-1",
      asli: ["Windy", "https://www.windy.com/-Waves-waves?waves,26.6,56.3,6"] },
    { judul: "Climate · 27.35°N 55.20°E, Hormozgan, Iran", sumber: "climate-maps.com", lebar: true, cuaca: true,
      src: "https://climate-maps.com/en/climate/point/27.3501/55.2012",
      asli: ["climate-maps", "https://climate-maps.com/en/climate/point/27.3501/55.2012"] },
  ];
  const kp = el("section", { class: "kartu lebar" });
  kp.innerHTML = `<h2>Live Maps · Strait of Hormuz and Iran</h2>` +
    `<div class="peta-grid">` +
    PETA.map((p) => `<figure class="${p.lebar ? "lebar" : ""}${p.cuaca ? " iklim" : ""}"><figcaption>` +
      `<span><b>${esc(p.judul)}</b><br><small style="color:var(--text-secondary)">${esc(p.sumber)}</small>` +
      (p.cuaca ? `<br><small class="cuaca-titik" style="color:var(--text-primary)">Current weather: loading…</small>` : "") + `</span>` +
      `<a href="${esc(p.asli[1])}" target="_blank" rel="noopener">${esc(p.asli[0])} ↗</a></figcaption>` +
      `<iframe src="${esc(p.src)}" title="${esc(p.judul)}" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe></figure>`).join("") +
    `</div>`;
  g.append(kp);
  // live weather at the climate point: Open-Meteo (free, no key, open CORS), read in the browser
  const ARAH = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"];
  fetch("https://api.open-meteo.com/v1/forecast?latitude=27.3501&longitude=55.2012&current=temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m,wind_gusts_10m&timezone=UTC")
    .then((r) => (r.ok ? r.json() : Promise.reject(r.status)))
    .then((j) => {
      const c = j.current, sel = kp.querySelector(".cuaca-titik");
      if (!c || !sel) return;
      sel.textContent = `Current weather: ${f1(c.temperature_2m)} °C · humidity ${f0(c.relative_humidity_2m)}% · ` +
        `wind ${ARAH[Math.round(c.wind_direction_10m / 45) % 8]} ${f0(c.wind_speed_10m)} km/h, gusts ${f0(c.wind_gusts_10m)} km/h`;
    })
    .catch(() => { const sel = kp.querySelector(".cuaca-titik"); if (sel) sel.textContent = "Current weather: unavailable"; });

  // next 7 days
  const kini = new Date(), batas = new Date(kini.getTime() + 7 * 864e5);
  const agenda = [];
  if (econ) for (const r of econ.kalender) {
    const w = r.wib ? new Date(r.wib.replace(" ", "T") + ":00+07:00") : new Date(r.tanggal + "T12:00:00+07:00");
    if (w >= new Date(kini.getTime() - 3 * 36e5) && w <= batas) agenda.push({ w, wib: r.wib, acara: r.acara, kepastian: r.kepastian });
  }
  if (fomc && fomc.berikut) {
    const w = new Date(fomc.berikut.wib.replace(" ", "T") + ":00+07:00");
    if (w <= batas) agenda.push({ w, wib: fomc.berikut.wib, acara: "FOMC Decision" + (fomc.berikut.sep ? " and Projections" : ""), kepastian: "exact" });
  }
  if (fomc && fomc.terbaru && fomc.terbaru.notulen_perkiraan) {
    const w = new Date(fomc.terbaru.notulen_perkiraan.replace(" ", "T") + ":00+07:00");
    if (w >= kini && w <= batas) agenda.push({ w, wib: fomc.terbaru.notulen_perkiraan, acara: "FOMC Minutes", kepastian: "computed" });
  }
  agenda.sort((a, b) => a.w - b.w);
  const KP = { exact: "Confirmed", computed: "Scheduled", estimated: "Tentative" };
  const k2 = el("section", { class: "kartu lebar" });
  k2.innerHTML = `<h2>Next 7 Days</h2>` +
    (agenda.length ? `<table><thead><tr><th>Date</th><th>Time</th><th>Event</th><th>Status</th></tr></thead><tbody>` + agenda.map((a) =>
      `<tr><td style="white-space:nowrap">${a.wib ? hariWIB(a.wib) : "–"}</td><td class="n">${a.wib ? a.wib.slice(11) : "–"}</td><td>${esc(a.acara)}</td>` +
      `<td style="white-space:nowrap">${KP[a.kepastian] || esc(a.kepastian)}</td></tr>`).join("") + `</tbody></table>`
      : `<p class="kosong">No scheduled releases in the next 7 days.</p>`);
  g.append(k2);

  isi.append(g);
};
