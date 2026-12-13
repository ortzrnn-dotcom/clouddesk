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
  const saring = el("div", { style: "display:flex;gap:.4rem;flex-wrap:wrap;margin:0 0 .8rem", role: "group", "aria-label": "Saring topik" });
  const pilihan = [{ nama: "Semua", n: d.artikel.length }, { nama: "Laporan", n: nLap }, ...d.topik.filter((t) => t.n)];
  const daftar = el("div");
  let aktif = "Semua";
  const gambar = () => {
    const xs = d.artikel.filter((x) => aktif === "Semua" || (aktif === "Laporan" ? x.jenis === "laporan" : x.topik.includes(aktif)));
    daftar.innerHTML = xs.length ? `<table><tbody>` + xs.map((x) =>
      `<tr><td style="white-space:nowrap;color:var(--text-secondary);width:1%">${tgl(x.terbit_utc)}</td>` +
      `<td><a href="${esc(x.link)}" target="_blank" rel="noopener" style="color:var(--text-primary)">${esc(x.judul)}</a>` +
      (baru(x) ? ` <small style="color:var(--accent)">● baru</small>` : "") +
      `<br><small style="color:var(--text-secondary)">${x.jenis === "laporan" ? "laporan · " : ""}${esc(x.topik.join(" · "))}</small></td></tr>`).join("") + `</tbody></table>`
      : `<p class="kosong">Tidak ada judul untuk topik ini.</p>`;
    for (const b of saring.children) {
      const on = b.dataset.t === aktif;
      b.setAttribute("aria-pressed", on);
      b.style.borderColor = on ? "var(--accent)" : "";
    }
  };
  for (const p of pilihan) {
    const b = el("button", { class: "pil", "data-t": p.nama, type: "button", style: "cursor:pointer;font:inherit" }, `<b>${esc(p.nama)}</b> ${f0(p.n)}`);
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
