// WEF: World Economic Forum headlines from the last 30 days, filterable by topic.
"use strict";

RENDER.wef = function (isi, d) {
  const g = el("div", { class: "grid" });
  const kini = Date.now();
  const tgl = (iso) => new Date(iso).toLocaleString("en-GB", { timeZone: "Asia/Jakarta", weekday: "short", day: "numeric", month: "short" });
  const baru = (x) => kini - new Date(x.pertama_dilihat_utc) < 24 * 36e5;

  const nBaru = d.artikel.filter(baru).length, nLap = d.artikel.filter((x) => x.jenis === "laporan").length;
  const k1 = el("section", { class: "kartu lebar" });
  k1.innerHTML = `<h2>World Economic Forum</h2>` +
    `<div class="tile-baris">` +
      `<div class="tile"><div class="lab">Articles · 7 Days</div><div class="hero">${f0(d.jumlah_7h)}</div></div>` +
      `<div class="tile"><div class="lab">Articles · 30 Days</div><div class="hero">${f0(d.jumlah)}</div></div>` +
      `<div class="tile"><div class="lab">New · 24 Hours</div><div class="hero">${f0(nBaru)}</div></div>` +
      `<div class="tile"><div class="lab">Reports</div><div class="hero">${f0(nLap)}</div></div>` +
    `</div>`;
  g.append(k1);

  const k2 = el("section", { class: "kartu lebar" });
  const saring = el("div", { class: "saring", role: "group", "aria-label": "Filter by topic" });
  const pilihan = [{ nama: "Semua", tampil: "All", n: d.artikel.length }, { nama: "Laporan", tampil: "Reports", n: nLap },
    ...d.topik.filter((t) => t.n).map((t) => ({ ...t, tampil: T(t.nama) }))];
  const daftar = el("div", { class: "daftar-berita" });
  let aktif = "Semua";
  const gambar = () => {
    const xs = d.artikel.filter((x) => aktif === "Semua" || (aktif === "Laporan" ? x.jenis === "laporan" : x.topik.includes(aktif)));
    daftar.innerHTML = xs.length ? xs.map((x) =>
      `<article class="berita"><div class="waktu">${tgl(x.terbit_utc)}${baru(x) ? ` <span style="color:var(--accent)">● New</span>` : ""}</div>` +
      `<a href="${esc(x.link)}" target="_blank" rel="noopener">${esc(x.judul)}</a>` +
      `<div class="label">${x.jenis === "laporan" ? "<b>Report</b> · " : ""}${esc(x.topik.map(T).join(" · "))}</div></article>`).join("")
      : `<p class="kosong">No articles for this topic.</p>`;
    for (const b of saring.children) {
      const on = b.dataset.t === aktif;
      b.setAttribute("aria-pressed", on);
      b.style.borderColor = on ? "var(--accent)" : "";
    }
  };
  for (const p of pilihan) {
    const b = el("button", { class: "pil", "data-t": p.nama, type: "button" }, `<b>${esc(p.tampil)}</b> ${f0(p.n)}`);
    b.onclick = () => { aktif = p.nama; gambar(); };
    saring.append(b);
  }
  k2.innerHTML = `<h2>Latest</h2>`;
  k2.append(saring, daftar);
  gambar();
  g.append(k2);

  isi.append(g);
};
