// Economic Calendar: official Investing.com widget (webmaster-tools/economic-calendar),
// installed with the repo owner's acceptance of Investing.com's terms (13 Dec 2026).
// Loaded directly from sslecal2.investing.com in the browser; no data is copied into the repo.
// The line "Real Time Economic Calendar provided by Investing.com" must stay.
"use strict";

RENDER.investing = (isi) => {
  const KOLOM = "exc_flags,exc_currency,exc_importance,exc_actual,exc_forecast,exc_previous";
  const UTAMA = "25,32,6,37,72,22,17,39,14,10,35,43,56,36,110,11,26,12,4,5";  // default selection of the official generator
  const src = (negara, jenis) => `https://sslecal2.investing.com?columns=${KOLOM}&features=datepicker,timezone` +
    `&countries=${negara}&calType=${jenis}&timeZone=27&lang=1`;  // timeZone 27 = GMT+7 Jakarta
  const tinggi = Math.max(600, innerHeight - 260);
  const KAL = [
    ["Today · Major Economies", UTAMA, "day"],
    ["This Week · United States", "5", "week"],
    ["This Week · Major Economies", UTAMA, "week"],
  ];

  const k = el("section", { class: "kartu lebar" });
  k.innerHTML = `<h2>Economic Calendar</h2>` +
    `<div class="kalender-grid">` + KAL.map(([judul, negara, jenis]) =>
      `<figure><figcaption>${esc(judul)}</figcaption>` +
      `<iframe src="${esc(src(negara, jenis))}" title="Economic calendar: ${esc(judul)}" loading="lazy" ` +
      `style="height:${tinggi}px" frameborder="0" allowtransparency="true" marginwidth="0" marginheight="0"></iframe></figure>`).join("") +
    `</div>` +
    `<div class="poweredBy" style="font-family: Arial, Helvetica, sans-serif;margin-top:.5rem"><span style="font-size: 11px;color: var(--text-secondary);text-decoration: none;">` +
    `Real Time Economic Calendar provided by <a href="https://www.investing.com/" rel="nofollow" target="_blank" ` +
    `style="font-size: 11px;color: var(--accent); font-weight: bold;" class="underline_link">Investing.com</a>.</span></div>`;
  const g = el("div", { class: "grid" });
  g.append(k);
  isi.append(g);
};
