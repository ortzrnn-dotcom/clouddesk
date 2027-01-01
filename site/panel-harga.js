// Markets: reads data/harga.json (pipelines/harga/ringkas.py).
"use strict";

RENDER.harga = function (isi, d) {
  const g = el("div", { class: "grid" });
  const ubah = (v, jenis) => v == null ? "–" : (v > 0 ? "+" : v < 0 ? "−" : "") + (jenis === "bp" ? f1(Math.abs(v)) + " bp" : f2(Math.abs(v)) + "%");
  const nilai = (a) => a.jenis === "bp" ? f2(a.nilai) + "%" : a.nilai >= 1000 ? f1(a.nilai) : f2(a.nilai);

  const k1 = el("section", { class: "kartu lebar" });
  const per = d.aset.map((a) => a.tanggal).sort().pop();
  k1.innerHTML = `<h2>Market Prices</h2><p class="ket">Daily close as of ${per ? tglPendek(per) : "–"}</p>` +
    `<div style="overflow-x:auto"><table><thead><tr><th>Asset</th><th class="n">Last</th><th class="n">1D</th><th class="n">5D</th><th class="n">1M</th><th class="n">YTD</th></tr></thead><tbody>` +
    d.aset.map((a) => `<tr><td>${esc(T(a.nama))} <small style="color:var(--text-secondary)">${esc(a.sym)}${a.tanggal !== per ? " · " + tglPendek(a.tanggal) : ""}</small></td>` +
      `<td class="n"><b>${nilai(a)}</b></td><td class="n" style="white-space:nowrap">${ubah(a.d1, a.jenis)}</td><td class="n" style="white-space:nowrap">${ubah(a.d5, a.jenis)}</td><td class="n" style="white-space:nowrap">${ubah(a.d21, a.jenis)}</td><td class="n" style="white-space:nowrap">${ubah(a.ytd, a.jenis)}</td></tr>`).join("") +
    `</tbody></table></div>`;
  g.append(k1);

  const e = d.emas;
  if (e) {
    const last = e.bar[0].c;
    const jarak = (ma) => ma == null ? "–" : (last >= ma ? "Price above by " : "Price below by ") + f1(Math.abs(last - ma));
    const posisi = 100 * (last - e.rendah_52m) / (e.tinggi_52m - e.rendah_52m);
    const k2 = el("section", { class: "kartu lebar" });
    k2.innerHTML = `<h2>Gold Futures (GC=F)</h2><p class="ket">Close ${tglPendek(e.bar[0].t)}: $${f1(last)}/oz</p>` +
      `<div class="tile-baris">` +
      `<div class="tile"><div class="lab">Average True Range (14D)</div><div class="hero">${f1(e.atr14)}</div><div class="dlt">${f2(100 * e.atr14 / last)}% of price</div></div>` +
      `<div class="tile"><div class="lab">50-Day Moving Average</div><div class="hero">${f1(e.ma50)}</div><div class="dlt">${jarak(e.ma50)}</div></div>` +
      `<div class="tile"><div class="lab">200-Day Moving Average</div><div class="hero">${f1(e.ma200)}</div><div class="dlt">${jarak(e.ma200)}</div></div>` +
      `<div class="tile"><div class="lab">12-Month Return</div><div class="hero">${ubah(e.ret_12b, "pct")}</div></div>` +
      `<div class="tile"><div class="lab">52-Week Range</div><div class="hero" style="font-size:1.15rem">${f1(e.rendah_52m)}–${f1(e.tinggi_52m)}</div>` +
        `<div class="meter"><span style="width:${posisi}%"></span></div></div>` +
      `</div>`;
    g.append(k2);

    const c1 = el("section", { class: "kartu" }, `<h2>Gold · 1 Year</h2>`);
    grafikGaris(c1, { x: e.seri.tanggal, y: e.seri.nilai, judul: "Gold GC=F", satuan: "$/oz", fmtY: f0 });
    g.append(c1);

    const k3 = el("section", { class: "kartu" });
    k3.innerHTML = `<h2>Gold · Last 10 Sessions</h2>` +
      `<div style="overflow-x:auto"><table><thead><tr><th>Date</th><th class="n">Open</th><th class="n">High</th><th class="n">Low</th><th class="n">Close</th><th class="n">Range</th></tr></thead><tbody>` +
      e.bar.map((x) => `<tr><td>${tglPendek(x.t)}</td><td class="n">${f1(x.o)}</td><td class="n">${f1(x.h)}</td><td class="n">${f1(x.l)}</td><td class="n"><b>${f1(x.c)}</b></td><td class="n">${f1(x.rentang)}</td></tr>`).join("") +
      `</tbody></table></div>`;
    g.append(k3);
  }

  isi.append(g);
};
