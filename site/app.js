// clouddesk — dashboard. Tiap panel membaca satu JSON di data/.
// Menambah pipeline baru = tambah satu entri di PANEL dan satu fungsi render.
"use strict";

const PANEL = [
  { id: "cot",   nama: "Positioning (COT)", file: "data/cot.json", basiJam: 24 * 9, render: renderCot },
  { id: "macro", nama: "Makro & bunga",     file: null, rencana: "Sel 15 Des" },
  { id: "econ",  nama: "Data ekonomi",      file: null, rencana: "Rab 16 Des" },
  { id: "fomc",  nama: "FOMC",              file: null, rencana: "Kam 17 Des" },
];

const fmt = new Intl.NumberFormat("id-ID");
const f0 = (v) => (v == null ? "–" : fmt.format(Math.round(v)));
const f1 = (v) => (v == null ? "–" : v.toLocaleString("id-ID", { minimumFractionDigits: 1, maximumFractionDigits: 1 }));
const sg = (v) => (v == null ? "–" : (v > 0 ? "+" : v < 0 ? "−" : "") + f0(Math.abs(v)));
const el = (tag, attrs = {}, html = "") => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  e.innerHTML = html;
  return e;
};
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

function jamWIB(iso) {
  const d = new Date(iso);
  return d.toLocaleString("id-ID", { timeZone: "Asia/Jakarta", day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" }) + " WIB";
}
function tglPendek(s) {
  const d = new Date(s + "T00:00:00Z");
  return d.toLocaleDateString("id-ID", { day: "2-digit", month: "short", year: "numeric", timeZone: "UTC" });
}

// ------------------------------------------------------------ status

function pil(p, data, err) {
  if (err) return `<span class="pil gagal"><span class="ikon">✕</span><b>${esc(p.nama)}</b> gagal dimuat</span>`;
  const umurJam = (Date.now() - new Date(data.dibuat_utc)) / 36e5;
  const basi = umurJam > p.basiJam;
  return `<span class="pil ${basi ? "basi" : "segar"}" title="dibuat ${jamWIB(data.dibuat_utc)}">` +
    `<span class="ikon">${basi ? "▲" : "●"}</span><b>${esc(p.nama)}</b> ${basi ? "basi · " : ""}${jamWIB(data.dibuat_utc)}</span>`;
}

// ------------------------------------------------------------ grafik garis (satu seri, satu sumbu)

function grafikGaris(wadah, { x, y, judul, satuan, nol = false, yMin, yMax, fmtY = f0 }) {
  const W = 640, H = 220, m = { l: 56, r: 12, t: 10, b: 24 };
  const pts = x.map((t, i) => [t, y[i]]).filter((p) => p[1] != null);
  if (pts.length < 2) { wadah.append(el("p", { class: "kosong" }, "Data belum cukup")); return; }
  const ys = pts.map((p) => p[1]);
  let lo = yMin ?? Math.min(...ys, nol ? 0 : Infinity), hi = yMax ?? Math.max(...ys, nol ? 0 : -Infinity);
  if (yMin == null || yMax == null) { const pad = (hi - lo) * 0.06 || 1; if (yMin == null) lo -= pad; if (yMax == null) hi += pad; }
  const sx = (i) => m.l + (i / (pts.length - 1)) * (W - m.l - m.r);
  const sy = (v) => m.t + (1 - (v - lo) / (hi - lo)) * (H - m.t - m.b);

  // tick bulat (1/2/5 × 10^n), sumbu diperluas ke kelipatan tick
  const kasar = (hi - lo) / 4, p10 = Math.pow(10, Math.floor(Math.log10(kasar)));
  const step = [1, 2, 2.5, 5, 10].map((k) => k * p10).find((k) => k >= kasar);
  if (yMin == null) lo = Math.floor(lo / step) * step;
  if (yMax == null) hi = Math.ceil(hi / step) * step;
  const ticks = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + step / 1e6; v += step) ticks.push(v);
  const tahun = []; let last = "";
  pts.forEach((p, i) => { const yr = p[0].slice(0, 4); if (yr !== last) { tahun.push([i, yr]); last = yr; } });

  let s = `<svg class="grafik" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="${esc(judul)}">`;
  ticks.forEach((v) => { s += `<line class="gridln" x1="${m.l}" x2="${W - m.r}" y1="${sy(v)}" y2="${sy(v)}"/><text x="${m.l - 6}" y="${sy(v) + 4}" text-anchor="end">${fmtY(v)}</text>`; });
  if (nol && lo < 0 && hi > 0) s += `<line class="nol" x1="${m.l}" x2="${W - m.r}" y1="${sy(0)}" y2="${sy(0)}"/>`;
  tahun.forEach(([i, yr], k) => { if (k > 0 || i > 8) s += `<text x="${sx(i)}" y="${H - 6}" text-anchor="middle">${yr}</text>`; });
  s += `<path class="garis" d="${pts.map((p, i) => (i ? "L" : "M") + sx(i).toFixed(1) + " " + sy(p[1]).toFixed(1)).join("")}"/>`;
  s += `<line class="silang" y1="${m.t}" y2="${H - m.b}" x1="-10" x2="-10"/><circle class="titik" r="4" cx="-10" cy="-10"/>`;
  s += `<rect x="${m.l}" y="0" width="${W - m.l - m.r}" height="${H}" fill="transparent"/></svg>`;
  wadah.insertAdjacentHTML("beforeend", s);

  const svg = wadah.lastElementChild, garis = svg.querySelector(".silang"), titik = svg.querySelector(".titik"), tip = document.getElementById("tip");
  const sembunyi = () => { tip.hidden = true; garis.setAttribute("x1", -10); garis.setAttribute("x2", -10); titik.setAttribute("cx", -10); };
  svg.addEventListener("pointermove", (ev) => {
    const r = svg.getBoundingClientRect();
    const vx = ((ev.clientX - r.left) / r.width) * W;
    const i = Math.max(0, Math.min(pts.length - 1, Math.round(((vx - m.l) / (W - m.l - m.r)) * (pts.length - 1))));
    const X = sx(i), Y = sy(pts[i][1]);
    garis.setAttribute("x1", X); garis.setAttribute("x2", X); titik.setAttribute("cx", X); titik.setAttribute("cy", Y);
    tip.innerHTML = `${tglPendek(pts[i][0])}<br><b>${fmtY(pts[i][1])}</b> ${esc(satuan)}`;
    tip.hidden = false;
    const tx = Math.min(ev.clientX + 12, window.innerWidth - tip.offsetWidth - 8);
    tip.style.left = tx + "px"; tip.style.top = ev.clientY - tip.offsetHeight - 10 + "px";
  });
  svg.addEventListener("pointerleave", sembunyi);

  // tampilan tabel untuk aksesibilitas
  const det = el("details", { class: "tabel" }, `<summary>Lihat sebagai tabel</summary>`);
  const gul = el("div", { class: "gulir" });
  gul.innerHTML = `<table><thead><tr><th>Tanggal</th><th class="n">${esc(satuan)}</th></tr></thead><tbody>` +
    pts.slice().reverse().map((p) => `<tr><td>${p[0]}</td><td class="n">${fmtY(p[1])}</td></tr>`).join("") + `</tbody></table>`;
  det.append(gul);
  wadah.append(det);
}

// ------------------------------------------------------------ panel COT

function tileIndex(lab, v) {
  const nada = v == null ? "" : v >= 80 ? "crowded long" : v <= 20 ? "crowded short" : "netral";
  return `<div class="tile"><div class="lab">COT index ${lab}</div><div class="hero">${f1(v)}</div>` +
    `<div class="dlt">${nada}</div><div class="meter"><i style="left:20%"></i><i style="left:80%"></i><span style="width:${v ?? 0}%"></span></div></div>`;
}

function renderCot(isi, d) {
  const g = el("div", { class: "grid" });
  for (const key of ["disagg_combined", "legacy_combined"]) {
    const L = d.laporan[key];
    if (!L) continue;
    const utama = L.tabel[0];
    const k = el("section", { class: "kartu" + (key === "disagg_combined" ? " lebar" : "") });
    k.innerHTML = `<h2>${esc(d.kontrak)} · ${esc(L.judul)}</h2>` +
      `<p class="ket">Posisi per Selasa ${tglPendek(L.report_date)} · ${f0(L.minggu_riwayat)} minggu riwayat sejak ${L.mulai.slice(0, 4)}</p>` +
      `<div class="tile-baris">` +
        `<div class="tile"><div class="lab">${esc(utama.nama)} net</div><div class="hero">${sg(utama.net)}</div><div class="dlt">w/w ${sg(utama.chg_net)} kontrak</div></div>` +
        `<div class="tile"><div class="lab">Open interest</div><div class="hero">${f0(L.oi)}</div><div class="dlt">w/w ${sg(L.chg_oi)}</div></div>` +
        tileIndex("1 tahun", L.index_1y) + tileIndex("3 tahun", L.index_3y) +
      `</div>` +
      `<table><thead><tr><th>Kategori</th><th class="n">Long</th><th class="n">Short</th><th class="n">Net</th><th class="n">% OI</th><th class="n">Δ net w/w</th></tr></thead><tbody>` +
      L.tabel.map((r) => `<tr><td>${esc(r.nama)}</td><td class="n">${f0(r.long)}</td><td class="n">${f0(r.short)}</td><td class="n">${sg(r.net)}</td><td class="n">${r.pct_oi == null ? "–" : f1(r.pct_oi) + "%"}</td><td class="n">${sg(r.chg_net)}</td></tr>`).join("") +
      `</tbody></table>`;
    g.append(k);

    if (key === "disagg_combined") {
      const c1 = el("section", { class: "kartu" }, `<h2>Managed money net · 3 tahun</h2><p class="ket">kontrak, mingguan</p>`);
      grafikGaris(c1, { x: L.seri.tanggal, y: L.seri[L.index_on], judul: "Managed money net", satuan: "kontrak", nol: true });
      const c2 = el("section", { class: "kartu" }, `<h2>COT index 1 tahun · managed money</h2><p class="ket">0–100; di atas 80 crowded long, di bawah 20 crowded short</p>`);
      grafikGaris(c2, { x: L.seri.tanggal, y: L.seri[L.index_on + "_index_1y"], judul: "COT index 1 tahun", satuan: "indeks", yMin: 0, yMax: 100, fmtY: f1 });
      g.append(c1, c2);
    }
  }
  const cat = el("section", { class: "kartu lebar" }, `<p class="ket" style="margin:0">${esc(d.catatan)} Sumber: ${esc(d.sumber)} · dibuat ${jamWIB(d.dibuat_utc)}.</p>`);
  g.append(cat);
  isi.append(g);
}

// ------------------------------------------------------------ rangka

async function muat() {
  const tab = document.getElementById("tab"), isi = document.getElementById("isi"), status = document.getElementById("status");
  const hasil = {};
  await Promise.all(PANEL.filter((p) => p.file).map(async (p) => {
    try {
      const r = await fetch(p.file + "?t=" + Date.now(), { cache: "no-store" });
      if (!r.ok) throw new Error(r.status);
      hasil[p.id] = { data: await r.json() };
    } catch (e) { hasil[p.id] = { err: e }; }
  }));
  status.innerHTML = PANEL.filter((p) => p.file).map((p) => pil(p, hasil[p.id].data, hasil[p.id].err)).join("");

  const buka = (id) => {
    for (const b of tab.children) b.setAttribute("aria-selected", b.dataset.id === id);
    isi.innerHTML = "";
    const p = PANEL.find((x) => x.id === id), h = hasil[id];
    if (!h || h.err) { isi.append(el("p", { class: "kosong" }, "Data belum tersedia. Workflow mungkin belum pernah jalan.")); return; }
    p.render(isi, h.data);
    history.replaceState(null, "", "#" + id);
  };
  for (const p of PANEL) {
    const b = el("button", { role: "tab", "data-id": p.id }, esc(p.nama) + (p.file ? "" : ` <small>· ${esc(p.rencana)}</small>`));
    if (!p.file) b.disabled = true; else b.onclick = () => buka(p.id);
    tab.append(b);
  }
  const awal = location.hash.slice(1);
  buka(PANEL.some((p) => p.id === awal && p.file) ? awal : PANEL.find((p) => p.file).id);
}
muat();
