// FOMC: reads data/fomc.json (pipelines/fomc/ringkas.py).
"use strict";

RENDER.fomc = function (isi, d) {
  const g = el("div", { class: "grid" });
  const pct = (v) => (v == null ? "–" : f2(v) + "%");
  const tgl = (s) => (s ? tglPendek(s) : "–");
  const AKSI = { raise: "Raised", lower: "Lowered", maintain: "Held" };
  const bl = (b) => esc(b);
  const wibTeks = (s) => s ? new Date(s.replace(" ", "T") + ":00+07:00").toLocaleString("en-GB", { timeZone: "Asia/Jakarta", weekday: "short", day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" }) : "–";
  const lr = (h) => (h === "Longer run" ? "Longer run" : esc(h));

  const t = d.terbaru, b = d.berikut;
  const k1 = el("section", { class: "kartu lebar" });
  k1.innerHTML = `<h2>Latest Decision and Next Meeting</h2>` +
    `<p class="ket">${t ? `${bl(t.bulan)} ${esc(t.hari)} meeting · <a href="${esc(t.url)}" target="_blank" rel="noopener" style="color:inherit">Statement</a>` : "No meetings held this year"}</p>` +
    (t ? `<div class="tile-baris">` +
      `<div class="tile"><div class="lab">Target Range</div><div class="hero">${f2(t.bawah)}–${f2(t.atas)}%</div>` +
        `<div class="dlt">${AKSI[t.aksi] || esc(t.aksi || "–")}${t.ubah_bp ? " " + (t.ubah_bp > 0 ? "+" : "−") + Math.abs(t.ubah_bp) + " bp" : ""}</div></div>` +
      `<div class="tile"><div class="lab">Vote</div><div class="hero">${esc(t.suara_setuju)}–${esc(t.suara_menolak)}</div>` +
        `<div class="dlt">${t.penentang ? "With dissent" : "Unanimous"}</div></div>` +
      `<div class="tile"><div class="lab">Interest on Reserve Balances</div><div class="hero">${pct(t.iorb)}</div><div class="dlt">ON RRP ${pct(t.on_rrp)}</div></div>` +
      `<div class="tile"><div class="lab">Minutes</div><div class="hero" style="font-size:1.15rem">${t.notulen ? "Released" : wibTeks(t.notulen_perkiraan)}</div>` +
        `<div class="dlt">${t.notulen ? esc(t.notulen) : "Expected"}</div></div>` +
      (b ? `<div class="tile"><div class="lab">Next Meeting</div><div class="hero" style="font-size:1.15rem">${wibTeks(b.wib)}</div>` +
        `<div class="dlt">${b.sep ? "With Summary of Economic Projections" : "No projections"}</div></div>` : "") +
      `</div>` +
      (t.penentang ? `<p class="ket" style="margin:0">Voting against: ${esc(t.penentang)}</p>` : "") : "");
  g.append(k1);

  const s = d.selisih;
  const k2 = el("section", { class: "kartu lebar" });
  if (s) {
    const tok = ([op, x]) => op === "=" ? esc(x)
      : op === "-" ? `<del style="color:var(--critical);text-decoration-thickness:1px" title="removed">${esc(x)}</del>`
      : `<ins style="color:var(--good);text-decoration:underline;text-underline-offset:3px" title="added">${esc(x)}</ins>`;
    k2.innerHTML = `<h2>Statement Changes · ${tgl(s.dari)} → ${tgl(s.ke)}</h2>` +
      `<p class="ket">${s.kata_tambah} words added · ${s.kata_hapus} words removed</p>` +
      s.blok.map((x) => x.sama != null
        ? `<p style="margin:6px 0;color:var(--text-secondary);font-size:.86rem">⋯ ${x.sama} unchanged ${x.sama === 1 ? "sentence" : "sentences"} ⋯</p>`
        : `<p style="margin:6px 0;line-height:1.6">${x.token.map(tok).join(" ")}</p>`).join("");
  } else k2.innerHTML = `<h2>Statement Changes</h2><p class="kosong">No prior statement to compare.</p>`;
  g.append(k2);

  // SEP
  if (d.sep) {
    const sp = d.sep, hz = sp.horizon;
    const sel = (v) => { if (v.median == null) return "–"; const dl = v.sebelum == null ? null : Math.round((v.median - v.sebelum) * 10) / 10;
      return `${f1(v.median)}${dl ? ` <small style="color:var(--text-secondary)">${dl > 0 ? "▲ +" : "▼ −"}${f1(Math.abs(dl))}</small>` : ""}`; };
    const k3 = el("section", { class: "kartu lebar" });
    k3.innerHTML = `<h2>Summary of Economic Projections · Median · ${tgl(sp.rapat.slice(0, 4) + "-" + sp.rapat.slice(4, 6) + "-" + sp.rapat.slice(6))}</h2>` +
      `<p class="ket">Percent · change vs ${esc(sp.edisi_sebelum)}</p>` +
      `<div style="overflow-x:auto"><table><thead><tr><th>Variable</th>${hz.map((h) => `<th class="n">${lr(h)}</th>`).join("")}</tr></thead><tbody>` +
      sp.tabel.map((r) => `<tr><td>${esc(T(r.nama))}</td>${hz.map((h) => `<td class="n">${r.nilai[h] ? sel(r.nilai[h]) : "–"}</td>`).join("")}</tr>`).join("") +
      `</tbody></table></div>`;
    g.append(k3);
  }

  // dot plot
  if (d.dot && d.dot.length) {
    const k4 = el("section", { class: "kartu lebar" });
    k4.innerHTML = `<h2>Dot Plot · Participants' Federal Funds Rate Projections</h2>`;
    dotPlot(k4, d.dot, t);
    g.append(k4);
  }

  const k5 = el("section", { class: "kartu" });
  k5.innerHTML = `<h2>${d.tahun} Meetings</h2><p class="ket">* Summary of Economic Projections</p><table><thead><tr><th>Meeting</th><th>Decision</th><th class="n">Target Range</th><th class="n">Vote</th></tr></thead><tbody>` +
    d.rapat.map((r) => `<tr${r.status !== "selesai" ? ' style="color:var(--text-secondary)"' : ""}><td>${bl(r.bulan)} ${esc(r.hari)}${r.sep ? "*" : ""}</td>` +
      `<td>${r.status === "selesai" ? (AKSI[r.aksi] || "–") : "Upcoming"}</td><td class="n">${r.bawah == null ? "–" : f2(r.bawah) + "–" + f2(r.atas)}</td>` +
      `<td class="n" ${r.penentang ? `title="${esc(r.penentang)}"` : ""}>${r.suara ? esc(r.suara) : "–"}</td></tr>`).join("") + `</tbody></table>`;
  g.append(k5);

  const k6 = el("section", { class: "kartu" });
  k6.innerHTML = `<h2>Monetary Policy Releases</h2><table><tbody>` +
    d.rilis.map((r) => `<tr><td style="white-space:nowrap">${jamWIB(r.utc)}</td><td><a href="${esc(r.url)}" target="_blank" rel="noopener" style="color:inherit;text-decoration-color:var(--text-secondary)">${esc(r.judul)}</a></td></tr>`).join("") +
    `</tbody></table>`;
  g.append(k6);

  isi.append(g);
};

// Dot plot: one column per horizon, one row of dots per level.
function dotPlot(wadah, dot, t) {
  const f3 = (v) => (v == null ? "–" : v.toLocaleString(LOC, { minimumFractionDigits: 2, maximumFractionDigits: 3 }));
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
    s += `<text x="${x0}" y="${H - 8}" text-anchor="middle" fill="var(--text-secondary)" font-size="11">${esc(h.horizon)}</text>`;
    if (h.median != null) s += `<line x1="${x0 - lebar * 0.44}" x2="${x0 + lebar * 0.44}" y1="${sy(h.median)}" y2="${sy(h.median)}" stroke="var(--text-primary)" stroke-width="1.5" stroke-dasharray="4 3"/>`;
    h.level.forEach(([lv, n]) => {
      const y = sy(lv), w0 = (n - 1) * JARAK;
      for (let k = 0; k < n; k++) s += `<circle cx="${(x0 - w0 / 2 + k * JARAK).toFixed(1)}" cy="${y.toFixed(1)}" r="${R}" fill="var(--series-1)"/>`;
      s += `<rect class="kena" x="${x0 - lebar / 2}" y="${y - 5}" width="${lebar}" height="10" fill="transparent" data-tip="${esc(h.horizon)} · ${f3(lv)}%<br><b>${n}</b> of ${h.n} participants${h.median === lv ? " · median" : ""}"/>`;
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
  // table view for screen readers / copying
  wadah.insertAdjacentHTML("beforeend", `<details class="tabel"><summary>View as table</summary><div class="gulir"><table><thead><tr><th>Horizon</th><th class="n">Median</th><th>Distribution (level: participants)</th></tr></thead><tbody>` +
    dot.map((h) => `<tr><td>${esc(h.horizon)}</td><td class="n">${f3(h.median)}%</td><td>${h.level.map(([l, n]) => `${f3(l)}: ${n}`).join(" · ")}</td></tr>`).join("") +
    `</tbody></table></div></details>`);
}
