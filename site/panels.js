// Daftar panel dashboard. Menambah pipeline = satu baris di sini + satu panel-<id>.js
// (yang mengisi RENDER[id]) + satu <script> di index.html. wf = nama workflow (status run
// di dashboard dan penjaga alat/jaga.py); basiJam = batas umur data sebelum ditandai basi.
window.REPO = "ortzrnn-dotcom/clouddesk";
window.PANEL = [
  { id: "ringkasan", nama: "Ringkasan", gabungan: true },
  { id: "cot",   nama: "Positioning (COT)", file: "data/cot.json",   wf: "cotdesk",   basiJam: 24 * 9 },
  { id: "macro", nama: "Makro & bunga",     file: "data/macro.json", wf: "macrodesk", basiJam: 80 },
  { id: "econ",  nama: "Data ekonomi",      file: "data/econ.json",  wf: "econ",      basiJam: 80 },
  { id: "fomc",  nama: "FOMC",              file: "data/fomc.json",  wf: "fomc",      basiJam: 80 },
  { id: "harga", nama: "Harga",             file: "data/harga.json", wf: "harga",     basiJam: 80 },
  { id: "wef",   nama: "WEF",               file: "data/wef.json",   wf: "wef",       basiJam: 36 },
  { id: "nbc",   nama: "NBC News",          file: "data/nbc.json",   wf: "nbc",       basiJam: 12 },
  { id: "bls",   nama: "BLS",               file: "data/bls.json",   wf: "bls",       basiJam: 30 },
  { id: "fed",   nama: "The Fed",           file: "data/fed.json",   wf: "resmi",     basiJam: 12 },
  { id: "wh",    nama: "White House",       file: "data/wh.json",    wf: "resmi",     basiJam: 12 },
  { id: "investing", nama: "Kalender Investing", gabungan: true },  // widget resmi, tanpa file data
];
window.RENDER = {};
