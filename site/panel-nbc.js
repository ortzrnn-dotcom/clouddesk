// Panel NBC News — portal berita 14 hari dengan saring kategori (perang, Iran, minyak, emas, ekonomi,
// suku bunga, Fed, presiden AS, pemerintahan, partai). Judul + ringkasan feed, tanpa penilaian.
"use strict";

RENDER.nbc = function (isi, d) {
  const g = el("div", { class: "grid" });
  const kini = Date.now();
  const tgl = (iso) => new Date(iso).toLocaleString("id-ID", { timeZone: "Asia/Jakarta", weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
  const umur = (iso) => kini - new Date(iso);
  const baru = (x) => umur(x.pertama_dilihat_utc) < 6 * 36e5;
  const gn = (x) => !x.link.includes("nbcnews.com/");

  const nBaru = d.artikel.filter(baru).length;
  const n24 = (k) => d.artikel.filter((x) => umur(x.terbit_utc) < 24 * 36e5 && k.some((t) => x.kategori.includes(t))).length;
  const k1 = el("section", { class: "kartu lebar" });
  k1.innerHTML = `<h2>NBC News · 14 hari</h2><p class="ket">${esc(d.catatan)}</p>` +
    `<div class="tile-baris">` +
      `<div class="tile"><div class="lab">Berita 24 jam</div><div class="hero">${f0(d.jumlah_24j)}</div><div class="dlt">dari ${f0(d.jumlah)} dalam 14 hari</div></div>` +
      `<div class="tile"><div class="lab">Baru 6 jam</div><div class="hero">${f0(nBaru)}</div><div class="dlt">pertama ditemukan pipeline</div></div>` +
      `<div class="tile"><div class="lab">Perang · Iran · minyak, 24 jam</div><div class="hero">${f0(n24(["Perang", "Iran", "Minyak"]))}</div><div class="dlt">judul</div></div>` +
      `<div class="tile"><div class="lab">Fed · suku bunga · ekonomi, 24 jam</div><div class="hero">${f0(n24(["The Fed", "Suku bunga", "Ekonomi", "Emas"]))}</div><div class="dlt">judul</div></div>` +
    `</div>`;
  g.append(k1);

  const k2 = el("section", { class: "kartu lebar" });
  const saring = el("div", { style: "display:flex;gap:.4rem;flex-wrap:wrap;margin:0 0 .8rem", role: "group", "aria-label": "Saring kategori" });
  const pilihan = [{ nama: "Semua", n: d.artikel.length }, ...d.kategori];
  const daftar = el("div");
  let aktif = "Semua";
  const gambar = () => {
    const xs = d.artikel.filter((x) => aktif === "Semua" || x.kategori.includes(aktif));
    daftar.innerHTML = xs.length ? `<table><tbody>` + xs.map((x) =>
      `<tr><td style="white-space:nowrap;color:var(--text-secondary);width:1%;vertical-align:top">${tgl(x.terbit_utc)}</td>` +
      `<td><a href="${esc(x.link)}" target="_blank" rel="noopener" style="color:var(--text-primary);font-weight:600">${esc(x.judul)}</a>` +
      (baru(x) ? ` <small style="color:var(--accent)">● baru</small>` : "") +
      (x.ringkas ? `<br><span style="color:var(--text-secondary)">${esc(x.ringkas)}</span>` : "") +
      `<br><small style="color:var(--text-secondary)">${esc(x.kategori.join(" · "))}` +
      `${x.jenis === "video" ? " · video" : ""} · ${gn(x) ? "via Google News" : esc(x.seksi)}</small></td></tr>`).join("") + `</tbody></table>`
      : `<p class="kosong">Belum ada berita NBC untuk kategori ini dalam 14 hari.</p>`;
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
  k2.innerHTML = `<h2>Berita terbaru</h2><p class="ket">Kategori ditebak dari kata di judul/ringkasan dan seksi NBC; satu berita bisa masuk beberapa kategori · "Lainnya" hanya dari feed resmi NBC</p>`;
  k2.append(saring, daftar);
  gambar();
  g.append(k2);

  g.append(el("section", { class: "kartu lebar" }, `<p class="ket" style="margin:0">Sumber: ${esc(d.sumber)} · dibuat ${jamWIB(d.dibuat_utc)}.</p>`));
  isi.append(g);
};
