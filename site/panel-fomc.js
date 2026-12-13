// Panel FOMC — membaca data/fomc.json (pipelines/fomc/ringkas.py).
"use strict";

RENDER.fomc = function (isi, d) {
  const g = el("div", { class: "grid" });
  const pct = (v) => (v == null ? "–" : f2(v) + "%");
  const tgl = (s) => (s ? tglPendek(s) : "–");
  const AKSI = { raise: "naik", lower: "turun", maintain: "tetap" };
  const BLN = { January: "Januari", February: "Februari", March: "Maret", April: "April", May: "Mei", June: "Juni", July: "Juli",
    August: "Agustus", September: "September", October: "Oktober", November: "November", December: "Desember" };
  const bl = (b) => esc(BLN[b] || b);
  const wibTeks = (s) => s ? new Date(s.replace(" ", "T") + ":00+07:00").toLocaleString("id-ID", { timeZone: "Asia/Jakarta", weekday: "short", day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" }) + " WIB" : "–";

  // keputusan terakhir + rapat berikut
  const t = d.terbaru, b = d.berikut;
  const k1 = el("section", { class: "kartu lebar" });
  k1.innerHTML = `<h2>Keputusan terakhir & rapat berikut</h2>` +
    `<p class="ket">${t ? `Rapat ${esc(t.hari)} ${bl(t.bulan)} (keputusan ${tgl(t.tanggal)}) · ${t.ketua ? esc(t.ketua) + " · " : ""}<a href="${esc(t.url)}" target="_blank" rel="noopener" style="color:inherit">pernyataan resmi</a>` : "Belum ada rapat tahun ini"}</p>` +
    (t ? `<div class="tile-baris">` +
      `<div class="tile"><div class="lab">Kisaran Fed funds</div><div class="hero">${f2(t.bawah)}–${f2(t.atas)}%</div>` +
        `<div class="dlt">${AKSI[t.aksi] || esc(t.aksi || "–")}${t.ubah_bp ? " " + (t.ubah_bp > 0 ? "+" : "−") + Math.abs(t.ubah_bp) + " bp" : ""}</div></div>` +
      `<div class="tile"><div class="lab">Suara</div><div class="hero">${esc(t.suara_setuju)}–${esc(t.suara_menolak)}</div>` +
        `<div class="dlt">${t.penentang ? "ada penentang" : "tanpa penentang"}</div></div>` +
      `<div class="tile"><div class="lab">IORB · ON RRP</div><div class="hero">${pct(t.iorb)}</div><div class="dlt">ON RRP ${pct(t.on_rrp)}</div></div>` +
      `<div class="tile"><div class="lab">Notulen rapat ini</div><div class="hero" style="font-size:1.15rem">${t.notulen ? "terbit" : wibTeks(t.notulen_perkiraan)}</div>` +
        `<div class="dlt">${t.notulen ? esc(t.notulen) : "perkiraan (3 minggu setelah keputusan)"}</div></div>` +
      (b ? `<div class="tile"><div class="lab">Rapat berikut</div><div class="hero" style="font-size:1.15rem">${wibTeks(b.wib)}</div>` +
        `<div class="dlt">${esc(b.hari)} ${bl(b.bulan)} · ${b.hari_lagi} hari lagi · ${b.sep ? "dengan SEP + dot" : "tanpa SEP"}</div></div>` : "") +
      `</div>` +
      (t.penentang ? `<p class="ket" style="margin:0">Penentang: ${esc(t.penentang)}</p>` : "") : "");
  g.append(k1);

  // selisih pernyataan
  const s = d.selisih;
  const k2 = el("section", { class: "kartu lebar" });
  if (s) {
    const tok = ([op, x]) => op === "=" ? esc(x)
      : op === "-" ? `<del style="color:var(--critical);text-decoration-thickness:1px" title="dihapus">${esc(x)}</del>`
      : `<ins style="color:var(--good);text-decoration:underline;text-underline-offset:3px" title="ditambah">${esc(x)}</ins>`;
    k2.innerHTML = `<h2>Perubahan pernyataan · ${tgl(s.dari)} → ${tgl(s.ke)}</h2>` +
      `<p class="ket">${s.kalimat_sama} dari ${s.kalimat_baru} kalimat sama · +${s.kata_tambah} kata ditambah (garis bawah) · −${s.kata_hapus} kata dihapus (dicoret) · dihitung otomatis, tanpa tafsiran</p>` +
      s.blok.map((x) => x.sama != null
        ? `<p style="margin:6px 0;color:var(--text-secondary);font-size:.86rem">⋯ ${x.sama} kalimat sama ⋯</p>`
        : `<p style="margin:6px 0;line-height:1.6">${x.token.map(tok).join(" ")}</p>`).join("");
  } else k2.innerHTML = `<h2>Perubahan pernyataan</h2><p class="kosong">Belum ada pembanding.</p>`;
  g.append(k2);

  // SEP
  if (d.sep) {
    const sp = d.sep, hz = sp.horizon;
    const sel = (v) => { if (v.median == null) return "–"; const dl = v.sebelum == null ? null : Math.round((v.median - v.sebelum) * 10) / 10;
      return `${f1(v.median)}${dl ? ` <small style="color:var(--text-secondary)">${dl > 0 ? "▲ +" : "▼ −"}${f1(Math.abs(dl))}</small>` : ""}`; };
    const k3 = el("section", { class: "kartu lebar" });
    k3.innerHTML = `<h2>Proyeksi ekonomi (SEP) · median · ${tgl(sp.rapat.slice(0, 4) + "-" + sp.rapat.slice(4, 6) + "-" + sp.rapat.slice(6))}</h2>` +
      `<p class="ket">persen · ▲/▼ = selisih terhadap ${"proyeksi " + bl(sp.edisi_sebelum.replace(" projection", ""))}; tanpa tanda = sama</p>` +
      `<div style="overflow-x:auto"><table><thead><tr><th>Variabel</th>${hz.map((h) => `<th class="n">${h === "Longer run" ? "Jangka panjang" : esc(h)}</th>`).join("")}</tr></thead><tbody>` +
      sp.tabel.map((r) => `<tr><td>${esc(r.nama)}</td>${hz.map((h) => `<td class="n">${r.nilai[h] ? sel(r.nilai[h]) : "–"}</td>`).join("")}</tr>`).join("") +
      `</tbody></table></div>`;
    g.append(k3);
  }

  // dot plot
  if (d.dot && d.dot.length) {
    const k4 = el("section", { class: "kartu lebar" });
    k4.innerHTML = `<h2>Dot plot · perkiraan suku bunga tiap peserta</h2><p class="ket">Satu titik = satu peserta FOMC (titik tengah kisaran, akhir tahun) · garis = median · pita = kisaran sekarang</p>`;
    dotPlot(k4, d.dot, t);
    g.append(k4);
  }

  // rapat tahun ini
  const k5 = el("section", { class: "kartu" });
  k5.innerHTML = `<h2>Rapat ${d.tahun}</h2><p class="ket">* = dengan SEP</p><table><thead><tr><th>Rapat</th><th>Aksi</th><th class="n">Kisaran</th><th class="n">Suara</th></tr></thead><tbody>` +
    d.rapat.map((r) => `<tr${r.status !== "selesai" ? ' style="color:var(--text-secondary)"' : ""}><td>${esc(r.hari)} ${bl(r.bulan)}${r.sep ? "*" : ""}</td>` +
      `<td>${r.status === "selesai" ? (AKSI[r.aksi] || "–") : "belum"}</td><td class="n">${r.bawah == null ? "–" : f2(r.bawah) + "–" + f2(r.atas)}</td>` +
      `<td class="n" ${r.penentang ? `title="${esc(r.penentang)}"` : ""}>${r.suara ? esc(r.suara) : "–"}</td></tr>`).join("") + `</tbody></table>`;
  g.append(k5);

  // rilis pers
  const k6 = el("section", { class: "kartu" });
  k6.innerHTML = `<h2>Rilis kebijakan moneter</h2><p class="ket">json/ne-press federalreserve.gov · jam WIB</p><table><tbody>` +
    d.rilis.map((r) => `<tr><td style="white-space:nowrap">${jamWIB(r.utc)}</td><td><a href="${esc(r.url)}" target="_blank" rel="noopener" style="color:inherit;text-decoration-color:var(--text-secondary)">${esc(r.judul)}</a></td></tr>`).join("") +
    `</tbody></table>`;
  g.append(k6);

  g.append(el("section", { class: "kartu lebar" }, `<p class="ket" style="margin:0">${esc(d.catatan)} Sumber: ${esc(d.sumber)} · dibuat ${jamWIB(d.dibuat_utc)}.` +
    (d.errors.length ? ` <b style="color:var(--critical)">Gagal: ${esc(d.errors.join("; "))}</b>` : "") + `</p>`));
  isi.append(g);
};

// Dot plot: kolom per horizon, satu baris titik per level. Skala seragam (tanpa distorsi lingkaran).
function dotPlot(wadah, dot, t) {
  const f3 = (v) => (v == null ? "–" : v.toLocaleString("id-ID", { minimumFractionDigits: 2, maximumFractionDigits: 3 }));
  const W = 760, H = 300, m = { l: 52, r: 10, t: 12, b: 28 }, R = 3.2, JARAK = 7.4;
  const semua = dot.flatMap((h) => h.level.map((x) => x[0])).concat(t ? [t.bawah, t.atas] : []);
  const lo = Math.floor(Math.min(...semua) * 2) / 2 - 0.25, hi = Math.ceil(Math.max(...semua) * 2) / 2 + 0.25;
  const lebar = (W - m.l - m.r) / dot.length;
  const cx = (i) => m.l + lebar * (i + 0.5);
  const sy = (v) => m.t + (1 - (v - lo) / (hi - lo)) * (H - m.t - m.b);
  let s = `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;display:block" role="img" aria-label="Dot plot FOMC">`;
  for (let v = Math.ceil(lo * 2) / 2; v <= hi; v += 0.5)
    s += `<line x1="${m.l}" x2="${W - m.r}" y1="${sy(v)}" y2="${sy(v)}" stroke="var(--grid)"/><text x="${m.l - 6}" y="${sy(v) + 4}" text-anchor="end" fill="var(--text-secondary)" font-size="11">${f2(v)}</text>`;
  if (t && t.bawah != null) s += `<rect x="${m.l}" width="${W - m.l - m.r}" y="${sy(t.atas)}" height="${sy(t.bawah) - sy(t.atas)}" fill="var(--text-secondary)" opacity=".12"/>`;
  dot.forEach((h, i) => {
    const x0 = cx(i);
    s += `<text x="${x0}" y="${H - 8}" text-anchor="middle" fill="var(--text-secondary)" font-size="11">${h.horizon === "Longer run" ? "Jangka panjang" : esc(h.horizon)}</text>`;
    if (h.median != null) s += `<line x1="${x0 - lebar * 0.44}" x2="${x0 + lebar * 0.44}" y1="${sy(h.median)}" y2="${sy(h.median)}" stroke="var(--text-primary)" stroke-width="1.5" stroke-dasharray="4 3"/>`;
    h.level.forEach(([lv, n]) => {
      const y = sy(lv), w0 = (n - 1) * JARAK;
      for (let k = 0; k < n; k++) s += `<circle cx="${(x0 - w0 / 2 + k * JARAK).toFixed(1)}" cy="${y.toFixed(1)}" r="${R}" fill="var(--series-1)"/>`;
      s += `<rect class="kena" x="${x0 - lebar / 2}" y="${y - 5}" width="${lebar}" height="10" fill="transparent" data-tip="${esc(h.horizon === "Longer run" ? "Jangka panjang" : h.horizon)} · ${f3(lv)}%<br><b>${n}</b> dari ${h.n} peserta${h.median === lv ? " · median" : ""}"/>`;
    });
  });
  s += `</svg>`;
  wadah.insertAdjacentHTML("beforeend", s);
  const tip = document.getElementById("tip");
  wadah.querySelectorAll("rect.kena").forEach((r) => {
    r.addEventListener("mousemove", (ev) => {
      tip.innerHTML = r.dataset.tip; tip.hidden = false;
      tip.style.left = Math.min(ev.clientX + 12, window.innerWidth - tip.offsetWidth - 8) + "px";
      tip.style.top = ev.clientY - tip.offsetHeight - 10 + "px";
    });
    r.addEventListener("mouseleave", () => { tip.hidden = true; });
  });
  // tabel untuk pembaca layar / salin angka
  wadah.insertAdjacentHTML("beforeend", `<details class="tabel"><summary>Lihat sebagai tabel</summary><div class="gulir"><table><thead><tr><th>Horizon</th><th class="n">Median</th><th>Sebaran (level: peserta)</th></tr></thead><tbody>` +
    dot.map((h) => `<tr><td>${h.horizon === "Longer run" ? "Jangka panjang" : esc(h.horizon)}</td><td class="n">${f3(h.median)}%</td><td>${h.level.map(([l, n]) => `${f3(l)}: ${n}`).join(" · ")}</td></tr>`).join("") +
    `</tbody></table></div></details>`);
}
