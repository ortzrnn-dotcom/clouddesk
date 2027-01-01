// Dashboard tabs. Adding a pipeline = one line here + one panel-<id>.js (filling RENDER[id])
// + one <script> in index.html. wf = workflow name (watched by alat/jaga.py); basiJam = max data age in hours.
window.REPO = "ortzrnn-dotcom/clouddesk";
window.PANEL = [
  { id: "ringkasan", nama: "Overview", gabungan: true },
  { id: "cot",   nama: "Positioning (COT)", file: "data/cot.json",   wf: "cotdesk",   basiJam: 24 * 9, sumber: "U.S. Commodity Futures Trading Commission (CFTC)" },
  { id: "macro", nama: "Rates & Macro",     file: "data/macro.json", wf: "macrodesk", basiJam: 80, sumber: "U.S. Treasury, Federal Reserve Bank of New York, CME Group" },
  { id: "econ",  nama: "Economic Data",     file: "data/econ.json",  wf: "econ",      basiJam: 80, sumber: "BLS, BEA, Federal Reserve, FRED" },
  { id: "fomc",  nama: "FOMC",              file: "data/fomc.json",  wf: "fomc",      basiJam: 80, sumber: "Federal Reserve Board" },
  { id: "harga", nama: "Markets",           file: "data/harga.json", wf: "harga",     basiJam: 80, sumber: "Yahoo Finance" },
  { id: "wef",   nama: "WEF",               file: "data/wef.json",   wf: "wef",       basiJam: 36, sumber: "World Economic Forum" },
  { id: "nbc",   nama: "NBC News",          file: "data/nbc.json",   wf: "nbc",       basiJam: 12, sumber: "NBC News" },
  { id: "bls",   nama: "BLS",               file: "data/bls.json",   wf: "bls",       basiJam: 30, sumber: "U.S. Bureau of Labor Statistics" },
  { id: "fed",   nama: "The Fed",           file: "data/fed.json",   wf: "resmi",     basiJam: 12, sumber: "Board of Governors of the Federal Reserve System" },
  { id: "wh",    nama: "White House",       file: "data/wh.json",    wf: "resmi",     basiJam: 12, sumber: "The White House" },
  { id: "investing", nama: "Economic Calendar", gabungan: true },  // official Investing.com widget, no data file
];
window.RENDER = {};
