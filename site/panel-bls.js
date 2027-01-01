// BLS: official U.S. statistical releases by category: upcoming, recent (with PDFs) and headline figures.
"use strict";

RENDER.bls = function (isi, d) {
  const g = el("div", { class: "grid" });
  const kini = Date.now();
  const hari = (iso) => new Date(iso).toLocaleDateString("en-GB", { timeZone: "Asia/Jakarta", weekday: "short", day: "numeric", month: "short", year: "numeric" });
  const jam = (iso) => new Date(iso).toLocaleTimeString("en-GB", { timeZone: "Asia/Jakarta", hour: "2-digit", minute: "2-digit" });
  const lagi = (iso) => { const h = Math.ceil((new Date(iso) - kini) / 864e5); return h <= 0 ? "Today" : h === 1 ? "Tomorrow" : "In " + h + " days"; };
  const tanda = (v) => (v > 0 ? "+" : v < 0 ? "−" : "");
  const fmt = (a, v) => v == null ? "–" : a.cara === "chg" ? tanda(v) + f0(Math.abs(v)) + "K"
    : (a.cara === "mm" || a.cara === "yy") ? tanda(v) + f2(Math.abs(v)) + "%"
    : Math.abs(v) >= 100 ? f0(v) : f1(v);
  const pdf = (url, teks) => `<a href="${esc(url)}" target="_blank" rel="noopener" style="color:var(--text-primary)">${teks}</a>`;
  const semua = d.rilis.flatMap((r) => r.akan.map((x) => ({ r, x })));

  const akan = semua.filter(({ x }) => new Date(x.utc) - kini <= 30 * 864e5).sort((a, b) => a.x.utc.localeCompare(b.x.utc));
  const baru = d.rilis.flatMap((r) => r.sudah.map((x, i) => ({ r, x, i }))).filter(({ x }) => kini - new Date(x.utc) <= 14 * 864e5)
    .sort((a, b) => b.x.utc.localeCompare(a.x.utc));
  const k1 = el("section", { class: "kartu" });
  k1.innerHTML = `<h2>Upcoming Releases · Next 30 Days</h2>` +
    (akan.length ? `<table><tbody>` + akan.map(({ r, x }) =>
      `<tr><td style="white-space:nowrap">${hari(x.utc)}<br><small style="color:var(--text-secondary)">${jam(x.utc)} · ${lagi(x.utc)}</small></td>` +
      `<td><a href="#bls-${esc(r.kode)}" style="color:var(--text-primary)">${esc(r.nama)}</a><br><small style="color:var(--text-secondary)">${esc(T(r.kategori))}${x.periode ? " · " + esc(T(x.periode)) : ""}</small></td></tr>`).join("") + `</tbody></table>`
      : `<p class="kosong">No releases scheduled in the next 30 days.</p>`);
  const k2 = el("section", { class: "kartu" });
  k2.innerHTML = `<h2>Recent Releases · Last 14 Days</h2>` +
    (baru.length ? `<table><tbody>` + baru.map(({ r, x, i }) =>
      `<tr><td style="white-space:nowrap">${hari(x.utc)}<br><small style="color:var(--text-secondary)">${jam(x.utc)}</small></td>` +
      `<td><a href="#bls-${esc(r.kode)}" style="color:var(--text-primary)">${esc(r.nama)}</a><br><small style="color:var(--text-secondary)">${esc(T(r.kategori))}${x.periode ? " · " + esc(T(x.periode)) : ""}</small></td>` +
      `<td style="white-space:nowrap">${pdf(i === 0 ? r.pdf_terbaru : x.pdf, "PDF ↗")}</td></tr>`).join("") + `</tbody></table>`
      : `<p class="kosong">No releases in the last 14 days.</p>`);
  g.append(k1, k2);

  const kp = el("section", { class: "kartu lebar" });
  const saring = el("div", { class: "saring", role: "group", "aria-label": "Filter by category" });
  const daftar = el("div", { class: "grid" });
  let aktif = "Semua";
  const kartuRilis = (r) => {
    const t = r.sudah[0], b = r.akan[0];
    return `<section class="kartu" id="bls-${esc(r.kode)}" style="background:var(--surface-2)">` +
      `<h2>${esc(r.nama)}</h2><p class="ket">${esc(T(r.kategori))}</p>` +
      (r.angka.length ? `<table><tbody>` + r.angka.map((a) =>
        `<tr><td>${esc(T(a.label))}<br><small style="color:var(--text-secondary)">${esc(T(a.periode))}</small></td>` +
        `<td style="text-align:right;white-space:nowrap"><b>${fmt(a, a.nilai)}</b><br><small style="color:var(--text-secondary)">Prior ${fmt(a, a.sebelum)}</small></td></tr>`).join("") + `</tbody></table>`
        : "") +
      `<p style="margin:.7rem 0 .3rem"><b>Latest:</b> ${t ? `${hari(t.utc)}${t.periode ? " (" + esc(T(t.periode)) + ")" : ""} · ${pdf(r.pdf_terbaru, "PDF ↗")} · ${pdf(r.html_terbaru, "HTML ↗")}` : "–"}</p>` +
      `<p style="margin:0 0 .55rem"><b>Next:</b> ${b ? `${hari(b.utc)} ${jam(b.utc)}${b.periode ? " (" + esc(T(b.periode)) + ")" : ""}` : "TBA"}</p>` +
      `<details><summary style="cursor:pointer;color:var(--text-secondary)">Release history (${r.sudah.length}) · Schedule (${r.akan.length})</summary>` +
      `<table><tbody>` + r.sudah.map((x, i) => `<tr><td>${hari(x.utc)}</td><td>${x.periode ? esc(T(x.periode)) : ""}</td><td>${pdf(i === 0 ? r.pdf_terbaru : x.pdf, "PDF ↗")}</td></tr>`).join("") +
      r.akan.map((x) => `<tr><td>${hari(x.utc)} ${jam(x.utc)}</td><td>${x.periode ? esc(T(x.periode)) : ""}</td><td style="color:var(--text-secondary)">Scheduled</td></tr>`).join("") +
      `</tbody></table><p class="ket" style="margin:.4rem 0 0">${pdf(r.arsip, "Archive at bls.gov ↗")}</p></details></section>`;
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
    const b = el("button", { class: "pil", "data-t": k, type: "button" }, `<b>${esc(k === "Semua" ? "All" : T(k))}</b> ${f0(n)}`);
    b.onclick = () => { aktif = k; gambar(); };
    saring.append(b);
  }
  kp.innerHTML = `<h2>Releases by Category</h2>`;
  kp.append(saring, daftar);
  gambar();
  g.append(kp);

  isi.append(g);
};
