// Panel Investing.com — widget resmi kalender ekonomi (webmaster-tools/economic-calendar),
// dipasang dengan persetujuan syarat Investing.com oleh pemilik repo (13 Des 2026).
// Tanpa pipeline: iframe dimuat langsung dari sslecal2.investing.com di browser, tidak ada data
// yang disalin ke repo. Baris "Real Time Economic Calendar provided by Investing.com" wajib tetap ada.
// Isi widget tidak melebar melewati ±650 px, jadi layar lebar diisi tiga kalender berdampingan.
"use strict";

RENDER.investing = (isi) => {
  const KOLOM = "exc_flags,exc_currency,exc_importance,exc_actual,exc_forecast,exc_previous";
  const UTAMA = "25,32,6,37,72,22,17,39,14,10,35,43,56,36,110,11,26,12,4,5";  // pilihan bawaan generator resmi
  const src = (negara, jenis) => `https://sslecal2.investing.com?columns=${KOLOM}&features=datepicker,timezone` +
    `&countries=${negara}&calType=${jenis}&timeZone=27&lang=1`;  // timeZone 27 = GMT+7 Jakarta
  const tinggi = Math.max(600, innerHeight - 260);
  const KAL = [
    ["Hari ini · negara utama", UTAMA, "day"],
    ["Minggu ini · Amerika Serikat", "5", "week"],
    ["Minggu ini · negara utama", UTAMA, "week"],
  ];

  const k = el("section", { class: "kartu lebar" });
  k.innerHTML = `<h2>Kalender ekonomi · Investing.com</h2>` +
    `<p class="ket">Widget resmi Investing.com, jam dalam WIB (GMT+7); tanggal dan zona waktu bisa diganti di dalam tiap kalender. ` +
    `Dimuat langsung dari Investing.com di browser: angka aktual, perkiraan, dan sebelumnya adalah milik Investing.com dan tidak disimpan di dashboard ini. ` +
    `Jadwal resmi rilis AS ada juga di tab BLS dan Data ekonomi.</p>` +
    `<div class="kalender-grid">` + KAL.map(([judul, negara, jenis]) =>
      `<figure><figcaption>${esc(judul)}</figcaption>` +
      `<iframe src="${esc(src(negara, jenis))}" title="Kalender ekonomi Investing.com: ${esc(judul)}" loading="lazy" ` +
      `style="height:${tinggi}px" frameborder="0" allowtransparency="true" marginwidth="0" marginheight="0"></iframe></figure>`).join("") +
    `</div>` +
    `<div class="poweredBy" style="font-family: Arial, Helvetica, sans-serif;margin-top:.5rem"><span style="font-size: 11px;color: var(--text-secondary);text-decoration: none;">` +
    `Real Time Economic Calendar provided by <a href="https://www.investing.com/" rel="nofollow" target="_blank" ` +
    `style="font-size: 11px;color: var(--accent); font-weight: bold;" class="underline_link">Investing.com</a>.</span></div>`;
  const g = el("div", { class: "grid" });
  g.append(k);
  isi.append(g);
};
