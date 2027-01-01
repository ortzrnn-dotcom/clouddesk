// NBC News: stories from the last 14 days, filterable by category.
"use strict";

RENDER.nbc = function (isi, d) {
  const g = el("div", { class: "grid" });
  const kini = Date.now();
  const tgl = (iso) => new Date(iso).toLocaleString("en-GB", { timeZone: "Asia/Jakarta", weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
  const umur = (iso) => kini - new Date(iso);
  const baru = (x) => umur(x.pertama_dilihat_utc) < 6 * 36e5;

  const nBaru = d.artikel.filter(baru).length;
  const n24 = (k) => d.artikel.filter((x) => umur(x.terbit_utc) < 24 * 36e5 && k.some((t) => x.kategori.includes(t))).length;
  const k1 = el("section", { class: "kartu lebar" });
  k1.innerHTML = `<h2>NBC News</h2>` +
    `<div class="tile-baris">` +
      `<div class="tile"><div class="lab">Stories · 24 Hours</div><div class="hero">${f0(d.jumlah_24j)}</div></div>` +
      `<div class="tile"><div class="lab">New · 6 Hours</div><div class="hero">${f0(nBaru)}</div></div>` +
      `<div class="tile"><div class="lab">War, Iran and Oil · 24 Hours</div><div class="hero">${f0(n24(["Perang", "Iran", "Minyak"]))}</div></div>` +
      `<div class="tile"><div class="lab">Fed, Rates and Economy · 24 Hours</div><div class="hero">${f0(n24(["The Fed", "Suku bunga", "Ekonomi", "Emas"]))}</div></div>` +
    `</div>`;
  g.append(k1);

  const k2 = el("section", { class: "kartu lebar" });
  const saring = el("div", { class: "saring", role: "group", "aria-label": "Filter by category" });
  const pilihan = [{ nama: "Semua", n: d.artikel.length }, ...d.kategori];
  const daftar = el("div", { class: "daftar-berita" });
  let aktif = "Semua";
  const gambar = () => {
    const xs = d.artikel.filter((x) => aktif === "Semua" || x.kategori.includes(aktif));
    daftar.innerHTML = xs.length ? xs.map((x) =>
      `<article class="berita"><div class="waktu">${tgl(x.terbit_utc)}${baru(x) ? ` <span style="color:var(--accent)">● New</span>` : ""}</div>` +
      `<a href="${esc(x.link)}" target="_blank" rel="noopener">${esc(x.judul)}</a>` +
      (x.ringkas ? `<p>${esc(x.ringkas)}</p>` : "") +
      `<div class="label"><b>${esc(x.kategori.map(T).join(" · "))}</b>${x.jenis === "video" ? " · Video" : ""}</div></article>`).join("")
      : `<p class="kosong">No stories in this category.</p>`;
    for (const b of saring.children) {
      const on = b.dataset.t === aktif;
      b.setAttribute("aria-pressed", on);
      b.style.borderColor = on ? "var(--accent)" : "";
    }
  };
  for (const p of pilihan) {
    const b = el("button", { class: "pil", "data-t": p.nama, type: "button" }, `<b>${esc(p.nama === "Semua" ? "All" : T(p.nama))}</b> ${f0(p.n)}`);
    b.onclick = () => { aktif = p.nama; gambar(); };
    saring.append(b);
  }
  k2.innerHTML = `<h2>Latest Stories</h2>`;
  k2.append(saring, daftar);
  gambar();
  g.append(k2);

  isi.append(g);
};
