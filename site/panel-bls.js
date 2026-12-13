// Panel BLS — rilis statistik resmi AS per kategori: akan rilis, sudah rilis (dengan PDF), angka utama.
// Angka dari BLS API; tanggal dari FRED + jadwal resmi BLS. PDF membuka berkas resmi di bls.gov. Tanpa penilaian.
"use strict";

RENDER.bls = function (isi, d) {
  const g = el("div", { class: "grid" });
  const kini = Date.now();
  const hari = (iso) => new Date(iso).toLocaleDateString("id-ID", { timeZone: "Asia/Jakarta", weekday: "short", day: "numeric", month: "short", year: "numeric" });
  const jam = (iso) => new Date(iso).toLocaleTimeString("id-ID", { timeZone: "Asia/Jakarta", hour: "2-digit", minute: "2-digit" });
  const lagi = (iso) => { const h = Math.ceil((new Date(iso) - kini) / 864e5); return h <= 0 ? "hari ini" : h === 1 ? "besok" : h + " hari lagi"; };
  const tanda = (v) => (v > 0 ? "+" : v < 0 ? "−" : "");
  const fmt = (a, v) => v == null ? "–" : a.cara === "chg" ? tanda(v) + f0(Math.abs(v)) + " rb"
    : (a.cara === "mm" || a.cara === "yy") ? tanda(v) + f2(Math.abs(v)) + "%"
    : Math.abs(v) >= 100 ? f0(v) : f1(v);
  const pdf = (url, teks) => `<a href="${esc(url)}" target="_blank" rel="noopener" style="color:var(--text-primary)">${teks}</a>`;
  const semua = d.rilis.flatMap((r) => r.akan.map((x) => ({ r, x })));

  // agenda: akan rilis 30 hari + baru rilis 14 hari
  const akan = semua.filter(({ x }) => new Date(x.utc) - kini <= 30 * 864e5).sort((a, b) => a.x.utc.localeCompare(b.x.utc));
  const baru = d.rilis.flatMap((r) => r.sudah.map((x, i) => ({ r, x, i }))).filter(({ x }) => kini - new Date(x.utc) <= 14 * 864e5)
    .sort((a, b) => b.x.utc.localeCompare(a.x.utc));
  const k1 = el("section", { class: "kartu" });
  k1.innerHTML = `<h2>Akan rilis · 30 hari</h2><p class="ket">Jam WIB · tanggal dari jadwal resmi BLS dan kalender FRED</p>` +
    (akan.length ? `<table><tbody>` + akan.map(({ r, x }) =>
      `<tr><td style="white-space:nowrap">${hari(x.utc)}<br><small style="color:var(--text-secondary)">${jam(x.utc)} WIB · ${lagi(x.utc)}</small></td>` +
      `<td><a href="#bls-${esc(r.kode)}" style="color:var(--text-primary)">${esc(r.nama)}</a><br><small style="color:var(--text-secondary)">${esc(r.kategori)}${x.periode ? " · data " + esc(x.periode) : ""}</small></td></tr>`).join("") + `</tbody></table>`
      : `<p class="kosong">Tidak ada rilis terjadwal 30 hari ke depan.</p>`);
  const k2 = el("section", { class: "kartu" });
  k2.innerHTML = `<h2>Sudah rilis · 14 hari</h2><p class="ket">PDF membuka berkas resmi di bls.gov</p>` +
    (baru.length ? `<table><tbody>` + baru.map(({ r, x, i }) =>
      `<tr><td style="white-space:nowrap">${hari(x.utc)}<br><small style="color:var(--text-secondary)">${jam(x.utc)} WIB</small></td>` +
      `<td><a href="#bls-${esc(r.kode)}" style="color:var(--text-primary)">${esc(r.nama)}</a><br><small style="color:var(--text-secondary)">${esc(r.kategori)}${x.periode ? " · data " + esc(x.periode) : ""}</small></td>` +
      `<td style="white-space:nowrap">${pdf(i === 0 ? r.pdf_terbaru : x.pdf, "PDF ↗")}</td></tr>`).join("") + `</tbody></table>`
      : `<p class="kosong">Tidak ada rilis dalam 14 hari terakhir.</p>`);
  g.append(k1, k2);

  // saring kategori + kartu per rilis
  const kp = el("section", { class: "kartu lebar" });
  const saring = el("div", { style: "display:flex;gap:.4rem;flex-wrap:wrap;margin:0 0 .8rem", role: "group", "aria-label": "Saring kategori" });
  const daftar = el("div", { class: "grid" });
  let aktif = "Semua";
  const kartuRilis = (r) => {
    const t = r.sudah[0], b = r.akan[0];
    return `<section class="kartu" id="bls-${esc(r.kode)}" style="background:var(--surface-2)">` +
      `<h2>${esc(r.nama)}</h2><p class="ket">${esc(r.kategori)} · rilis ${esc(r.jam_et)} ET</p>` +
      (r.angka.length ? `<table><tbody>` + r.angka.map((a) =>
        `<tr><td>${esc(a.label)}<br><small style="color:var(--text-secondary)">${esc(a.periode)}</small></td>` +
        `<td style="text-align:right;white-space:nowrap"><b>${fmt(a, a.nilai)}</b><br><small style="color:var(--text-secondary)">sebelumnya ${fmt(a, a.sebelum)}</small></td></tr>`).join("") + `</tbody></table>`
        : `<p class="ket">Rilis tingkat negara bagian/daerah: angka lengkap ada di PDF.</p>`) +
      `<p style="margin:.7rem 0 .3rem"><b>Terakhir:</b> ${t ? `${hari(t.utc)}${t.periode ? " (data " + esc(t.periode) + ")" : ""} · ${pdf(r.pdf_terbaru, "PDF terbaru ↗")} · ${pdf(r.html_terbaru, "HTML ↗")}` : "–"}</p>` +
      `<p style="margin:0 0 .55rem"><b>Berikut:</b> ${b ? `${hari(b.utc)} ${jam(b.utc)} WIB${b.periode ? " (data " + esc(b.periode) + ")" : ""} · ${lagi(b.utc)}` : "jadwal belum ada di sumber"}</p>` +
      `<details><summary style="cursor:pointer;color:var(--text-secondary)">Riwayat rilis dan PDF (${r.sudah.length}) · jadwal (${r.akan.length})</summary>` +
      `<table><tbody>` + r.sudah.map((x, i) => `<tr><td>${hari(x.utc)}</td><td>${x.periode ? esc(x.periode) : ""}</td><td>${pdf(i === 0 ? r.pdf_terbaru : x.pdf, "PDF ↗")}</td></tr>`).join("") +
      r.akan.map((x) => `<tr><td>${hari(x.utc)} ${jam(x.utc)} WIB</td><td>${x.periode ? esc(x.periode) : ""}</td><td style="color:var(--text-secondary)">akan rilis</td></tr>`).join("") +
      `</tbody></table><p class="ket" style="margin:.4rem 0 0">${pdf(r.arsip, "Semua arsip di bls.gov ↗")}</p></details></section>`;
  };
  const gambar = () => {
    daftar.innerHTML = d.rilis.filter((r) => aktif === "Semua" || r.kategori === aktif).map(kartuRilis).join("");
    for (const b of saring.children) {
      const on = b.dataset.t === aktif;
      b.setAttribute("aria-pressed", on);
      b.style.borderColor = on ? "var(--accent)" : "";
    }
  };
  for (const k of ["Semua", ...d.kategori]) {
    const n = k === "Semua" ? d.rilis.length : d.rilis.filter((r) => r.kategori === k).length;
    const b = el("button", { class: "pil", "data-t": k, type: "button", style: "cursor:pointer;font:inherit" }, `<b>${esc(k)}</b> ${f0(n)}`);
    b.onclick = () => { aktif = k; gambar(); };
    saring.append(b);
  }
  kp.innerHTML = `<h2>Rilis BLS per kategori</h2><p class="ket">${esc(d.catatan)}</p>`;
  kp.append(saring, daftar);
  gambar();
  g.append(kp);

  g.append(el("section", { class: "kartu lebar" }, `<p class="ket" style="margin:0">Sumber: ${esc(d.sumber)}${d.jadwal_disalin ? ` · jadwal resmi disalin ${esc(d.jadwal_disalin)}` : ""} · dibuat ${jamWIB(d.dibuat_utc)}.</p>`));
  isi.append(g);
};
