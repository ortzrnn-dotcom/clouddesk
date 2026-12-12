// Daftar panel dashboard. Menambah pipeline = satu baris di sini + satu panel-<id>.js
// (yang mengisi RENDER[id]) + satu <script> di index.html.
window.PANEL = [
  { id: "cot",   nama: "Positioning (COT)", file: "data/cot.json",   basiJam: 24 * 9 },
  { id: "macro", nama: "Makro & bunga",     file: "data/macro.json", basiJam: 80 },
  { id: "econ",  nama: "Data ekonomi",      file: "data/econ.json",  basiJam: 80 },
  { id: "fomc",  nama: "FOMC",              file: null, rencana: "Kam 17 Des" },
];
window.RENDER = {};
