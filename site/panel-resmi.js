// The Fed and White House: official releases from both sites' RSS feeds, filterable by category and topic.
"use strict";

function panelResmi(isi, d, o) {
  const g = el("div", { class: "grid" });
  const kini = Date.now();
  const tgl = (iso) => iso ? new Date(iso).toLocaleString("en-GB", { timeZone: "Asia/Jakarta", weekday: "short", day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" }) : "–";
  const waktu = (x) => x.terbit_utc || x.pertama_dilihat_utc;
  const umur = (x) => kini - new Date(waktu(x));
  const baru = (x) => kini - new Date(x.pertama_dilihat_utc) < 6 * 36e5 && umur(x) < 48 * 36e5;
  const n30 = (k) => d.item.filter((x) => umur(x) < 30 * 864e5 && k.includes(x.kategori)).length;

  const k1 = el("section", { class: "kartu lebar" });
  k1.innerHTML = `<h2>${esc(o.judul)}</h2><div class="tile-baris">` +
    `<div class="tile"><div class="lab">Releases · 24 Hours</div><div class="hero">${f0(d.jumlah_24j)}</div></div>` +
    `<div class="tile"><div class="lab">New · 6 Hours</div><div class="hero">${f0(d.item.filter(baru).length)}</div></div>` +
    o.tile.map(([lab, k]) => `<div class="tile"><div class="lab">${esc(lab)} · 30 Days</div><div class="hero">${f0(n30(k))}</div></div>`).join("") +
    `<div class="tile"><div class="lab">Latest Release</div><div class="hero" style="font-size:1.15rem">${d.item.length ? tgl(waktu(d.item[0])) : "–"}</div></div>` +
    `</div>`;
  g.append(k1);

  const k2 = el("section", { class: "kartu lebar" });
  const barisKat = el("div", { class: "saring", role: "group", "aria-label": "Filter by category" });
  const barisTop = el("div", { class: "saring", role: "group", "aria-label": "Filter by topic" });
  const daftar = el("div", { class: "daftar-berita" });
  let kat = "Semua", top = "Semua topik";
  const gambar = () => {
    const xs = d.item.filter((x) => (kat === "Semua" || x.kategori === kat) && (top === "Semua topik" || x.topik.includes(top)));
    daftar.innerHTML = xs.length ? xs.map((x) =>
      `<article class="berita"><div class="waktu">${tgl(waktu(x))}${baru(x) ? ` <span style="color:var(--accent)">● New</span>` : ""}</div>` +
      `<a href="${esc(x.link)}" target="_blank" rel="noopener">${esc(x.judul)}</a>` +
      (x.ringkas ? `<p>${esc(x.ringkas)}</p>` : "") +
      `<div class="label"><b>${esc(T(x.kategori))}</b>${x.topik.length ? " · " + esc(x.topik.map(T).join(" · ")) : ""}</div></article>`).join("")
      : `<p class="kosong">No releases match this selection.</p>`;
    for (const b of barisKat.children) { const on = b.dataset.t === kat; b.setAttribute("aria-pressed", on); b.style.borderColor = on ? "var(--accent)" : ""; }
    for (const b of barisTop.children) { const on = b.dataset.t === top; b.setAttribute("aria-pressed", on); b.style.borderColor = on ? "var(--accent)" : ""; }
  };
  const tombol = (baris, nama, tampil, n, pilih) => {
    const b = el("button", { class: "pil", "data-t": nama, type: "button" }, `<b>${esc(tampil)}</b> ${f0(n)}`);
    b.onclick = () => { pilih(nama); gambar(); };
    baris.append(b);
  };
  tombol(barisKat, "Semua", "All categories", d.item.length, (v) => { kat = v; });
  d.kategori.filter((k) => k.n).forEach((k) => tombol(barisKat, k.nama, T(k.nama), k.n, (v) => { kat = v; }));
  tombol(barisTop, "Semua topik", "All topics", d.item.length, (v) => { top = v; });
  d.topik.filter((k) => k.n).forEach((k) => tombol(barisTop, k.nama, T(k.nama), k.n, (v) => { top = v; }));
  k2.innerHTML = `<h2>Latest Releases</h2>`;
  k2.append(barisKat, barisTop, daftar);
  gambar();
  g.append(k2);

  isi.append(g);
}

RENDER.fed = (isi, d) => panelResmi(isi, d, {
  judul: "Federal Reserve · Official Releases",
  tile: [["Monetary Policy", ["Kebijakan moneter"]], ["Speeches & Testimony", ["Pidato", "Kesaksian di Kongres"]]],
});
RENDER.wh = (isi, d) => panelResmi(isi, d, {
  judul: "The White House · Presidential Actions and News",
  tile: [["Executive Orders & Memoranda", ["Perintah eksekutif", "Memorandum presiden"]], ["Proclamations & Fact Sheets", ["Proklamasi", "Fact sheet"]]],
});
