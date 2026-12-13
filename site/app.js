// clouddesk — rangka dashboard + helper bersama + panel COT.
// Daftar panel ada di panels.js; panel lain di panel-<id>.js (mendaftar ke RENDER).
"use strict";

const fmt = new Intl.NumberFormat("id-ID");
const f0 = (v) => (v == null ? "–" : fmt.format(Math.round(v)));
const f1 = (v) => (v == null ? "–" : v.toLocaleString("id-ID", { minimumFractionDigits: 1, maximumFractionDigits: 1 }));
const f2 = (v) => (v == null ? "–" : v.toLocaleString("id-ID", { minimumFractionDigits: 2, maximumFractionDigits: 2 }));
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

// Masalah satu panel: run terakhir gagal > data basi > sebagian sumber gagal.
function daftarError(d) {
  const e = d && d.errors;
  if (Array.isArray(e)) return e.map(String);
  if (e && typeof e === "object") return Object.entries(e).map(([k, v]) => k + ": " + v);
  return [];
}
function statusPanel(p, data, run) {
  const masalah = [];
  if (run && run.gagal) masalah.push("run terakhir gagal");
  if (data && (Date.now() - new Date(data.dibuat_utc)) / 36e5 > p.basiJam) masalah.push("data basi");
  const err = daftarError(data);
  if (err.length) masalah.push(err.length + " sumber gagal");
  const kelas = run && run.gagal ? "gagal" : masalah.length ? "basi" : "segar";
  return { kelas, ikon: kelas === "gagal" ? "✕" : kelas === "basi" ? "▲" : "●", masalah, err };
}
function pil(p, data, err, run) {
  if (err) return `<span class="pil gagal"><span class="ikon">✕</span><b>${esc(p.nama)}</b> gagal dimuat</span>`;
  const s = statusPanel(p, data, run);
  return `<a class="pil ${s.kelas}" href="#${p.id}" style="text-decoration:none" title="dibuat ${jamWIB(data.dibuat_utc)}${s.err.length ? " · " + esc(s.err.join("; ")) : ""}">` +
    `<span class="ikon">${s.ikon}</span><b>${esc(p.nama)}</b> ${s.masalah.length ? esc(s.masalah.join(", ")) + " · " : ""}${jamWIB(data.dibuat_utc)}</a>`;
}

// ------------------------------------------------------------ grafik garis (satu seri, satu sumbu)

function grafikGaris(wadah, { x, y, judul, satuan, nol = false, yMin, yMax, fmtY = f0 }) {
  // Digambar dalam piksel asli (viewBox = ukuran tampil) dan digambar ulang saat lebar berubah,
  // jadi teks sumbu tidak melar di layar lebar.
  const pts = x.map((t, i) => [t, y[i]]).filter((p) => p[1] != null);
  if (pts.length < 2) { wadah.append(el("p", { class: "kosong" }, "Data belum cukup")); return; }
  const ys = pts.map((p) => p[1]);
  let lo = yMin ?? Math.min(...ys, nol ? 0 : Infinity), hi = yMax ?? Math.max(...ys, nol ? 0 : -Infinity);
  if (yMin == null || yMax == null) { const pad = (hi - lo) * 0.06 || 1; if (yMin == null) lo -= pad; if (yMax == null) hi += pad; }
  // tick bulat (1/2/5 × 10^n), sumbu diperluas ke kelipatan tick
  const kasar = (hi - lo) / 4, p10 = Math.pow(10, Math.floor(Math.log10(kasar)));
  const step = [1, 2, 2.5, 5, 10].map((k) => k * p10).find((k) => k >= kasar);
  if (yMin == null) lo = Math.floor(lo / step) * step;
  if (yMax == null) hi = Math.ceil(hi / step) * step;
  const ticks = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + step / 1e6; v += step) ticks.push(v);
  const tahun = []; let last = "";
  pts.forEach((p, i) => { const yr = p[0].slice(0, 4); if (yr !== last) { tahun.push([i, yr]); last = yr; } });

  const kotak = el("div", { class: "grafik-wadah" });
  wadah.append(kotak);
  const tip = document.getElementById("tip");
  let lebarLalu = 0;
  const gambar = () => {
    const rem = parseFloat(getComputedStyle(document.documentElement).fontSize) || 14;
    const W = Math.max(280, Math.round(kotak.clientWidth || 640)), H = Math.round(rem * 16);
    const m = { l: Math.round(rem * 4.2), r: 12, t: 10, b: Math.round(rem * 1.9) };
    const sx = (i) => m.l + (i / (pts.length - 1)) * (W - m.l - m.r);
    const sy = (v) => m.t + (1 - (v - lo) / (hi - lo)) * (H - m.t - m.b);
    let s = `<svg class="grafik" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="${esc(judul)}">`;
    ticks.forEach((v) => { s += `<line class="gridln" x1="${m.l}" x2="${W - m.r}" y1="${sy(v)}" y2="${sy(v)}"/><text x="${m.l - 6}" y="${sy(v) + 4}" text-anchor="end">${fmtY(v)}</text>`; });
    if (nol && lo < 0 && hi > 0) s += `<line class="nol" x1="${m.l}" x2="${W - m.r}" y1="${sy(0)}" y2="${sy(0)}"/>`;
    tahun.forEach(([i, yr], k) => { if (k > 0 || i > 8) s += `<text x="${sx(i)}" y="${H - 6}" text-anchor="middle">${yr}</text>`; });
    s += `<path class="garis" d="${pts.map((p, i) => (i ? "L" : "M") + sx(i).toFixed(1) + " " + sy(p[1]).toFixed(1)).join("")}"/>`;
    s += `<line class="silang" y1="${m.t}" y2="${H - m.b}" x1="-10" x2="-10"/><circle class="titik" r="4" cx="-10" cy="-10"/>`;
    s += `<rect x="${m.l}" y="0" width="${W - m.l - m.r}" height="${H}" fill="transparent"/></svg>`;
    kotak.innerHTML = s;
    const svg = kotak.firstElementChild, garis = svg.querySelector(".silang"), titik = svg.querySelector(".titik");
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
    svg.addEventListener("pointerleave", () => { tip.hidden = true; garis.setAttribute("x1", -10); garis.setAttribute("x2", -10); titik.setAttribute("cx", -10); });
  };
  gambar();
  new ResizeObserver(() => {
    const w = kotak.clientWidth;
    if (w && Math.abs(w - lebarLalu) > 4) { lebarLalu = w; gambar(); }
  }).observe(kotak);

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

// Satu pasar: kartu tiap laporan (utama dulu) + grafik kelompok utama.
function kartuPasar(g, P) {
  for (const key of [P.utama, "legacy_combined"]) {
    const L = P.laporan[key];
    if (!L) continue;
    const utama = L.tabel[0], isUtama = key === P.utama;
    const k = el("section", { class: "kartu" + (isUtama ? " lebar" : "") });
    k.innerHTML = `<h2>${esc(P.kontrak)} · ${esc(L.judul)}</h2>` +
      `<p class="ket">Posisi per Selasa ${tglPendek(L.report_date)} · ${f0(L.minggu_riwayat)} minggu riwayat sejak ${L.mulai.slice(0, 4)} · ${esc(P.arah)}</p>` +
      `<div class="tile-baris">` +
        `<div class="tile"><div class="lab">${esc(utama.nama)} net</div><div class="hero">${sg(utama.net)}</div><div class="dlt">w/w ${sg(utama.chg_net)} kontrak</div></div>` +
        `<div class="tile"><div class="lab">Open interest</div><div class="hero">${f0(L.oi)}</div><div class="dlt">w/w ${sg(L.chg_oi)}</div></div>` +
        tileIndex("1 tahun", L.index_1y) + tileIndex("3 tahun", L.index_3y) +
      `</div>` +
      `<div class="gulir"><table><thead><tr><th>Kategori</th><th class="n">Long</th><th class="n">Short</th><th class="n">Net</th><th class="n">% OI</th><th class="n">Δ net w/w</th></tr></thead><tbody>` +
      L.tabel.map((r) => `<tr><td>${esc(r.nama)}</td><td class="n">${f0(r.long)}</td><td class="n">${f0(r.short)}</td><td class="n">${sg(r.net)}</td><td class="n">${r.pct_oi == null ? "–" : f1(r.pct_oi) + "%"}</td><td class="n">${sg(r.chg_net)}</td></tr>`).join("") +
      `</tbody></table></div>`;
    g.append(k);

    if (isUtama && L.seri) {
      const c1 = el("section", { class: "kartu" }, `<h2>${esc(utama.nama)} net · ${esc(P.label)} · 3 tahun</h2><p class="ket">kontrak, mingguan · ${esc(P.arah)}</p>`);
      grafikGaris(c1, { x: L.seri.tanggal, y: L.seri[L.index_on], judul: utama.nama + " net " + P.label, satuan: "kontrak", nol: true });
      const c2 = el("section", { class: "kartu" }, `<h2>COT index 1 tahun · ${esc(utama.nama.toLowerCase())} · ${esc(P.label)}</h2><p class="ket">0–100; di atas 80 crowded long, di bawah 20 crowded short</p>`);
      grafikGaris(c2, { x: L.seri.tanggal, y: L.seri[L.index_on + "_index_1y"], judul: "COT index 1 tahun " + P.label, satuan: "indeks", yMin: 0, yMax: 100, fmtY: f1 });
      g.append(c1, c2);
    }
  }
}

function renderCot(isi, d) {
  // cot.json lama (emas saja) belum punya `pasar`: bungkus jadi satu pasar.
  const pasar = d.pasar || [{ id: "gold", label: "Emas", kontrak: d.kontrak, utama: "disagg_combined", arah: "net positif = long emas", laporan: d.laporan }];
  const g = el("div", { class: "grid" });

  // Ringkasan semua pasar: kelompok spekulan utama (managed money untuk emas, leveraged funds untuk mata uang).
  const kr = el("section", { class: "kartu lebar" });
  const nada = (v) => (v == null ? "–" : v >= 80 ? "crowded long" : v <= 20 ? "crowded short" : "netral");
  kr.innerHTML = `<h2>Semua pasar · spekulan utama</h2>` +
    `<p class="ket">Emas: managed money (Disaggregated). Mata uang: leveraged funds (TFF). Klik baris untuk membuka rinciannya.</p>` +
    `<div class="gulir"><table><thead><tr><th>Pasar</th><th>Kelompok</th><th class="n">Net</th><th class="n">Δ net w/w</th><th class="n">% OI</th><th class="n">Index 1 th</th><th class="n">Index 3 th</th><th>Status 3 th</th><th>Posisi per</th></tr></thead><tbody>` +
    pasar.map((P) => {
      const L = P.laporan[P.utama], u = L.tabel[0];
      return `<tr data-id="${esc(P.id)}" style="cursor:pointer"><td><b>${esc(P.label)}</b></td><td>${esc(u.nama)}</td><td class="n">${sg(u.net)}</td><td class="n">${sg(u.chg_net)}</td>` +
        `<td class="n">${u.pct_oi == null ? "–" : f1(u.pct_oi) + "%"}</td><td class="n">${f1(L.index_1y)}</td><td class="n">${f1(L.index_3y)}</td><td>${nada(L.index_3y)}</td><td>${tglPendek(L.report_date)}</td></tr>`;
    }).join("") + `</tbody></table></div>`;
  g.append(kr);

  const kp = el("section", { class: "kartu lebar" }, `<h2>Rincian pasar</h2>`);
  const baris = el("div", { class: "saring", role: "group", "aria-label": "Pilih pasar" });
  kp.append(baris);
  g.append(kp);
  const rinci = el("div", { class: "grid lebar" });
  g.append(rinci);

  let pilih = sessionStorage.getItem("cot-pasar");
  if (!pasar.some((P) => P.id === pilih)) pilih = pasar[0].id;
  const gambar = () => {
    sessionStorage.setItem("cot-pasar", pilih);
    for (const b of baris.children) { const on = b.dataset.id === pilih; b.setAttribute("aria-pressed", on); b.style.borderColor = on ? "var(--accent)" : ""; }
    for (const tr of kr.querySelectorAll("tr[data-id]")) tr.style.background = tr.dataset.id === pilih ? "var(--surface-2)" : "";
    rinci.innerHTML = "";
    kartuPasar(rinci, pasar.find((P) => P.id === pilih));
  };
  for (const P of pasar) {
    const b = el("button", { class: "pil", type: "button", "data-id": P.id }, `<b>${esc(P.label)}</b>`);
    b.onclick = () => { pilih = P.id; gambar(); };
    baris.append(b);
  }
  for (const tr of kr.querySelectorAll("tr[data-id]")) tr.onclick = () => { pilih = tr.dataset.id; gambar(); kp.scrollIntoView({ behavior: "smooth", block: "start" }); };

  const cat = el("section", { class: "kartu lebar" }, `<p class="ket" style="margin:0">${esc(d.catatan)} Kontrak mata uang CME dihargai dalam USD per unit mata uang itu, jadi net positif = long mata uang itu terhadap USD; indeks USD sebaliknya. Sumber: ${esc(d.sumber)} · dibuat ${jamWIB(d.dibuat_utc)}.</p>`);
  isi.append(g);
  gambar();
  g.append(cat);
}
RENDER.cot = renderCot;

// ------------------------------------------------------------ rangka

// Run terakhir tiap workflow dari API publik GitHub (tanpa token, 60 permintaan/jam per IP).
// Gagal diambil = status run tidak ditampilkan; data tetap tampil.
async function ambilRun() {
  try {
    const r = await fetch(`https://api.github.com/repos/${window.REPO}/actions/runs?per_page=60&status=completed`, { cache: "no-store" });
    if (!r.ok) return null;
    const out = {};
    for (const x of (await r.json()).workflow_runs) {
      const wf = x.path.split("/").pop().replace(".yml", "");
      // Deploy Pages yang dibatalkan oleh deploy lebih baru menandai run "cancelled": bukan gagal.
      if (!out[wf]) out[wf] = { gagal: x.conclusion === "failure" || x.conclusion === "timed_out", hasil: x.conclusion, url: x.html_url, waktu: x.updated_at };
    }
    return out;
  } catch (e) { return null; }
}

async function muat() {
  const PANEL = window.PANEL;
  const tab = document.getElementById("tab"), isi = document.getElementById("isi"), status = document.getElementById("status");
  const hasil = {};
  const [runs] = await Promise.all([ambilRun(), ...PANEL.filter((p) => p.file).map(async (p) => {
    try {
      const r = await fetch(p.file + "?t=" + Date.now(), { cache: "no-store" });
      if (!r.ok) throw new Error(r.status);
      hasil[p.id] = { data: await r.json() };
    } catch (e) { hasil[p.id] = { err: e }; }
  })]);
  status.innerHTML = PANEL.filter((p) => p.file).map((p) => pil(p, hasil[p.id].data, hasil[p.id].err, runs && runs[p.wf])).join("");
  const konteks = { hasil, runs, PANEL };
  const aktif = (p) => p.file || p.gabungan;

  const buka = (id) => {
    for (const b of tab.children) b.setAttribute("aria-selected", b.dataset.id === id);
    isi.innerHTML = "";
    const p = PANEL.find((x) => x.id === id), h = hasil[id];
    if (!p.gabungan && (!h || h.err)) { isi.append(el("p", { class: "kosong" }, "Data belum tersedia. Workflow mungkin belum pernah jalan.")); return; }
    RENDER[p.id](isi, h ? h.data : null, konteks);
    if (location.hash !== "#" + id) history.replaceState(null, "", "#" + id);
    window.scrollTo(0, 0);
  };
  for (const p of PANEL) {
    const b = el("button", { role: "tab", "data-id": p.id }, esc(p.nama) + (aktif(p) ? "" : ` <small>· ${esc(p.rencana)}</small>`));
    if (!aktif(p)) b.disabled = true; else b.onclick = () => buka(p.id);
    tab.append(b);
  }
  // Tautan #id (pil status, kartu ringkasan) membuka tab yang bersangkutan.
  window.addEventListener("hashchange", () => { const id = location.hash.slice(1); if (PANEL.some((p) => p.id === id && aktif(p))) buka(id); });
  const awal = location.hash.slice(1);
  buka(PANEL.some((p) => p.id === awal && aktif(p)) ? awal : PANEL.find(aktif).id);
}
// Jalan setelah semua <script> (termasuk panel-*.js) selesai dimuat.
document.addEventListener("DOMContentLoaded", muat);
