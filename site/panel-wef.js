// Panel WEF — judul artikel/laporan World Economic Forum 30 hari, dengan saring topik. Judul saja, tanpa penilaian.
"use strict";

RENDER.wef = function (isi, d) {
  const g = el("div", { class: "grid" });
  const kini = Date.now();
  const tgl = (iso) => new Date(iso).toLocaleString("id-ID", { timeZone: "Asia/Jakarta", weekday: "short", day: "numeric", month: "short" });
  const baru = (x) => kini - new Date(x.pertama_dilihat_utc) < 24 * 36e5;

  const nBaru = d.artikel.filter(baru).length, nLap = d.artikel.filter((x) => x.jenis === "laporan").length;
  const k1 = el("section", { class: "kartu lebar" });
  k1.innerHTML = `<h2>World Economic Forum · 30 hari</h2><p class="ket">${esc(d.catatan)}</p>` +
    `<div class="tile-baris">` +
      `<div class="tile"><div class="lab">Artikel 7 hari</div><div class="hero">${f0(d.jumlah_7h)}</div><div class="dlt">dari ${f0(d.jumlah)} dalam 30 hari</div></div>` +
      `<div class="tile"><div class="lab">Baru 24 jam</div><div class="hero">${f0(nBaru)}</div><div class="dlt">pertama ditemukan pipeline</div></div>` +
      `<div class="tile"><div class="lab">Laporan</div><div class="hero">${f0(nLap)}</div><div class="dlt">judul berisi report/outlook/index</div></div>` +
    `</div>`;
  g.append(k1);

  const k2 = el("section", { class: "kartu lebar" });
  const saring = el("div", { class: "saring", role: "group", "aria-label": "Saring topik" });
  const pilihan = [{ nama: "Semua", n: d.artikel.length }, { nama: "Laporan", n: nLap }, ...d.topik.filter((t) => t.n)];
  const daftar = el("div", { class: "daftar-berita" });
  let aktif = "Semua";
  const gambar = () => {
    const xs = d.artikel.filter((x) => aktif === "Semua" || (aktif === "Laporan" ? x.jenis === "laporan" : x.topik.includes(aktif)));
    daftar.innerHTML = xs.length ? xs.map((x) =>
      `<article class="berita"><div class="waktu">${tgl(x.terbit_utc)}${baru(x) ? ` <span style="color:var(--accent)">● baru</span>` : ""}</div>` +
      `<a href="${esc(x.link)}" target="_blank" rel="noopener">${esc(x.judul)}</a>` +
      `<div class="label">${x.jenis === "laporan" ? "<b>laporan</b> · " : ""}${esc(x.topik.join(" · "))}</div></article>`).join("")
      : `<p class="kosong">Tidak ada judul untuk topik ini.</p>`;
    for (const b of saring.children) {
      const on = b.dataset.t === aktif;
      b.setAttribute("aria-pressed", on);
      b.style.borderColor = on ? "var(--accent)" : "";
    }
  };
  for (const p of pilihan) {
    const b = el("button", { class: "pil", "data-t": p.nama, type: "button" }, `<b>${esc(p.nama)}</b> ${f0(p.n)}`);
    b.onclick = () => { aktif = p.nama; gambar(); };
    saring.append(b);
  }
  k2.innerHTML = `<h2>Judul terbaru</h2><p class="ket">Tautan membuka artikel di weforum.org lewat Google News · topik ditebak dari kata di judul, satu artikel bisa punya beberapa topik</p>`;
  k2.append(saring, daftar);
  gambar();
  g.append(k2);

  g.append(el("section", { class: "kartu lebar" }, `<p class="ket" style="margin:0">Sumber: ${esc(d.sumber)} · dibuat ${jamWIB(d.dibuat_utc)}.</p>`));
  isi.append(g);
};
