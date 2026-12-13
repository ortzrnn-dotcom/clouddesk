// Panel Harga — membaca data/harga.json (pipelines/harga/ringkas.py). Angka saja, tanpa sinyal.
"use strict";

RENDER.harga = function (isi, d) {
  const g = el("div", { class: "grid" });
  const ubah = (v, jenis) => v == null ? "–" : (v > 0 ? "+" : v < 0 ? "−" : "") + (jenis === "bp" ? f1(Math.abs(v)) + " bp" : f2(Math.abs(v)) + "%");
  const nilai = (a) => a.jenis === "bp" ? f2(a.nilai) + "%" : a.nilai >= 1000 ? f1(a.nilai) : f2(a.nilai);

  const k1 = el("section", { class: "kartu lebar" });
  const per = d.aset.map((a) => a.tanggal).sort().pop();
  k1.innerHTML = `<h2>Recap harga</h2><p class="ket">Penutupan harian Yahoo per ${per ? tglPendek(per) : "–"} · 5 hari / 21 hari = bar bursa · imbal hasil dalam basis poin</p>` +
    `<div style="overflow-x:auto"><table><thead><tr><th>Aset</th><th class="n">Terakhir</th><th class="n">1 hari</th><th class="n">5 hari</th><th class="n">21 hari</th><th class="n">Sejak awal tahun</th></tr></thead><tbody>` +
    d.aset.map((a) => `<tr><td>${esc(a.nama)} <small style="color:var(--text-secondary)">${esc(a.sym)}${a.tanggal !== per ? " · per " + tglPendek(a.tanggal) : ""}</small></td>` +
      `<td class="n"><b>${nilai(a)}</b></td><td class="n" style="white-space:nowrap">${ubah(a.d1, a.jenis)}</td><td class="n" style="white-space:nowrap">${ubah(a.d5, a.jenis)}</td><td class="n" style="white-space:nowrap">${ubah(a.d21, a.jenis)}</td><td class="n" style="white-space:nowrap">${ubah(a.ytd, a.jenis)}</td></tr>`).join("") +
    `</tbody></table></div>`;
  g.append(k1);

  const e = d.emas;
  if (e) {
    const last = e.bar[0].c;
    const jarak = (ma) => ma == null ? "–" : (last >= ma ? "di atas " : "di bawah ") + f1(Math.abs(last - ma));
    const k2 = el("section", { class: "kartu lebar" });
    k2.innerHTML = `<h2>Emas · struktur harian</h2><p class="ket">GC=F futures COMEX · penutupan ${tglPendek(e.bar[0].t)} = ${f1(last)} $/oz</p>` +
      `<div class="tile-baris">` +
      `<div class="tile"><div class="lab">ATR 14 hari</div><div class="hero">${f1(e.atr14)}</div><div class="dlt">$/oz · ${f2(100 * e.atr14 / last)}% dari harga</div></div>` +
      `<div class="tile"><div class="lab">MA50</div><div class="hero">${f1(e.ma50)}</div><div class="dlt">harga ${jarak(e.ma50)}</div></div>` +
      `<div class="tile"><div class="lab">MA200</div><div class="hero">${f1(e.ma200)}</div><div class="dlt">harga ${jarak(e.ma200)}</div></div>` +
      `<div class="tile"><div class="lab">Return 12 bulan</div><div class="hero">${ubah(e.ret_12b, "pct")}</div><div class="dlt">252 bar bursa</div></div>` +
      `<div class="tile"><div class="lab">Rentang 52 minggu</div><div class="hero" style="font-size:1.15rem">${f1(e.rendah_52m)}–${f1(e.tinggi_52m)}</div>` +
        `<div class="dlt">harga di ${f0(100 * (last - e.rendah_52m) / (e.tinggi_52m - e.rendah_52m))}% rentang</div>` +
        `<div class="meter"><span style="width:${100 * (last - e.rendah_52m) / (e.tinggi_52m - e.rendah_52m)}%"></span></div></div>` +
      `</div>`;
    g.append(k2);

    const c1 = el("section", { class: "kartu" }, `<h2>Emas · 1 tahun</h2><p class="ket">penutupan harian, $/oz</p>`);
    grafikGaris(c1, { x: e.seri.tanggal, y: e.seri.nilai, judul: "Emas GC=F", satuan: "$/oz", fmtY: f0 });
    g.append(c1);

    const k3 = el("section", { class: "kartu" });
    k3.innerHTML = `<h2>Emas · 10 hari terakhir</h2><p class="ket">OHLC harian $/oz · rentang = high − low</p>` +
      `<div style="overflow-x:auto"><table><thead><tr><th>Tanggal</th><th class="n">Open</th><th class="n">High</th><th class="n">Low</th><th class="n">Close</th><th class="n">Rentang</th></tr></thead><tbody>` +
      e.bar.map((x) => `<tr><td>${tglPendek(x.t)}</td><td class="n">${f1(x.o)}</td><td class="n">${f1(x.h)}</td><td class="n">${f1(x.l)}</td><td class="n"><b>${f1(x.c)}</b></td><td class="n">${f1(x.rentang)}</td></tr>`).join("") +
      `</tbody></table></div>`;
    g.append(k3);
  }

  g.append(el("section", { class: "kartu lebar" }, `<p class="ket" style="margin:0">${esc(d.catatan)} Sumber: ${esc(d.sumber)} · dibuat ${jamWIB(d.dibuat_utc)}.` +
    (d.errors.length ? ` <b style="color:var(--critical)">Gagal: ${esc(d.errors.join("; "))}</b>` : "") + `</p>`));
  isi.append(g);
};
