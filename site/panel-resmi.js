// Panel The Fed dan White House — rilis resmi dari RSS kedua situs, disaring per kategori resmi
// dan per topik (kata kunci). Judul + ringkasan feed + tautan, tanpa penilaian.
"use strict";

function panelResmi(isi, d, o) {
  const g = el("div", { class: "grid" });
  const kini = Date.now();
  const tgl = (iso) => iso ? new Date(iso).toLocaleString("id-ID", { timeZone: "Asia/Jakarta", weekday: "short", day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" }) : "–";
  const waktu = (x) => x.terbit_utc || x.pertama_dilihat_utc;
  const umur = (x) => kini - new Date(waktu(x));
  const baru = (x) => kini - new Date(x.pertama_dilihat_utc) < 6 * 36e5 && umur(x) < 48 * 36e5;
  const n30 = (k) => d.item.filter((x) => umur(x) < 30 * 864e5 && k.includes(x.kategori)).length;

  const k1 = el("section", { class: "kartu lebar" });
  k1.innerHTML = `<h2>${esc(o.judul)}</h2><p class="ket">${esc(d.catatan)}</p><div class="tile-baris">` +
    `<div class="tile"><div class="lab">Rilis 24 jam</div><div class="hero">${f0(d.jumlah_24j)}</div><div class="dlt">dari ${f0(d.jumlah)} tersimpan</div></div>` +
    `<div class="tile"><div class="lab">Baru 6 jam</div><div class="hero">${f0(d.item.filter(baru).length)}</div><div class="dlt">pertama ditemukan pipeline</div></div>` +
    o.tile.map(([lab, k]) => `<div class="tile"><div class="lab">${esc(lab)}, 30 hari</div><div class="hero">${f0(n30(k))}</div><div class="dlt">${esc(k.join(" · "))}</div></div>`).join("") +
    `<div class="tile"><div class="lab">Rilis terakhir</div><div class="hero" style="font-size:1.15rem">${d.item.length ? tgl(waktu(d.item[0])) : "–"}</div><div class="dlt">WIB</div></div>` +
    `</div>`;
  g.append(k1);

  const k2 = el("section", { class: "kartu lebar" });
  const barisKat = el("div", { class: "saring", role: "group", "aria-label": "Saring kategori" });
  const barisTop = el("div", { class: "saring", role: "group", "aria-label": "Saring topik" });
  const daftar = el("div", { class: "daftar-berita" });
  let kat = "Semua", top = "Semua topik";
  const gambar = () => {
    const xs = d.item.filter((x) => (kat === "Semua" || x.kategori === kat) && (top === "Semua topik" || x.topik.includes(top)));
    daftar.innerHTML = xs.length ? xs.map((x) =>
      `<article class="berita"><div class="waktu">${tgl(waktu(x))} WIB${baru(x) ? ` <span style="color:var(--accent)">● baru</span>` : ""}</div>` +
      `<a href="${esc(x.link)}" target="_blank" rel="noopener">${esc(x.judul)}</a>` +
      (x.ringkas ? `<p>${esc(x.ringkas)}</p>` : "") +
      `<div class="label"><b>${esc(x.kategori)}</b>${x.topik.length ? " · " + esc(x.topik.join(" · ")) : ""}</div></article>`).join("")
      : `<p class="kosong">Tidak ada rilis untuk pilihan ini.</p>`;
    for (const b of barisKat.children) { const on = b.dataset.t === kat; b.setAttribute("aria-pressed", on); b.style.borderColor = on ? "var(--accent)" : ""; }
    for (const b of barisTop.children) { const on = b.dataset.t === top; b.setAttribute("aria-pressed", on); b.style.borderColor = on ? "var(--accent)" : ""; }
  };
  const tombol = (baris, nama, n, pilih) => {
    const b = el("button", { class: "pil", "data-t": nama, type: "button" }, `<b>${esc(nama)}</b> ${f0(n)}`);
    b.onclick = () => { pilih(nama); gambar(); };
    baris.append(b);
  };
  tombol(barisKat, "Semua", d.item.length, (v) => { kat = v; });
  d.kategori.filter((k) => k.n).forEach((k) => tombol(barisKat, k.nama, k.n, (v) => { kat = v; }));
  tombol(barisTop, "Semua topik", d.item.length, (v) => { top = v; });
  d.topik.filter((k) => k.n).forEach((k) => tombol(barisTop, k.nama, k.n, (v) => { top = v; }));
  k2.innerHTML = `<h2>Rilis terbaru</h2><p class="ket">Baris atas: kategori resmi · baris bawah: topik dari kata kunci (satu rilis bisa punya beberapa topik) · klik judul untuk membuka dokumen aslinya</p>`;
  k2.append(barisKat, barisTop, daftar);
  gambar();
  g.append(k2);

  g.append(el("section", { class: "kartu lebar" }, `<p class="ket" style="margin:0">Sumber: ${esc(d.sumber)} · dibuat ${jamWIB(d.dibuat_utc)}.${d.errors && d.errors.length ? " Catatan: " + esc(d.errors.join("; ")) : ""}</p>`));
  isi.append(g);
}

RENDER.fed = (isi, d) => panelResmi(isi, d, {
  judul: "The Fed · rilis resmi",
  tile: [["Kebijakan moneter", ["Kebijakan moneter"]], ["Pidato & kesaksian", ["Pidato", "Kesaksian di Kongres"]]],
});
RENDER.wh = (isi, d) => panelResmi(isi, d, {
  judul: "White House · kebijakan dan tindakan presiden",
  tile: [["Perintah eksekutif & memorandum", ["Perintah eksekutif", "Memorandum presiden"]], ["Proklamasi & fact sheet", ["Proklamasi", "Fact sheet"]]],
});
