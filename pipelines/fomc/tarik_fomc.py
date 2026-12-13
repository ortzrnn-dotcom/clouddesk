#!/usr/bin/env python3
"""Tarik semua dokumen FOMC satu tahun dari federalreserve.gov.

Sumber tunggal: halaman kalender FOMC. Dokumen yang sudah ada tidak diunduh ulang,
jadi aman dijalankan lagi setelah rilis baru (mis. notulen Oktober, rapat Desember).

    python3 -I ~/TC/fomcdesk/tarik_fomc.py [tahun]

Hasil:
    raw/<tahun>/   berkas asli
    teks/<tahun>/  teks bersih per dokumen
    data/fomc_<tahun>_rapat.csv     satu baris per rapat
    data/fomc_<tahun>_sep.csv       tabel 1 SEP (median, central tendency, range)
    data/fomc_<tahun>_dot.csv       dot plot (jumlah peserta per level)
    data/fomc_<tahun>_dokumen.csv   inventaris dokumen + URL
    data/fomc_<tahun>_rilis.csv     rilis pers kebijakan moneter (termasuk di luar rapat)
"""
import csv
import html
import json
import re
import site
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

# python3 -I mengabaikan user site, tempat PyMuPDF terpasang.
sys.path.append(site.getusersitepackages())
try:
    import fitz  # PyMuPDF: hanya untuk teks transkrip konferensi pers (nama ketua)
except ImportError:  # clouddesk: jalan terus tanpa transkrip
    fitz = None

BASE = "https://www.federalreserve.gov"
ROOT = Path(__file__).resolve().parent
UA = {"User-Agent": "Mozilla/5.0"}


def fetch(url, path):
    if path.exists() and path.stat().st_size > 0:
        return "ada"
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        path.write_bytes(r.read())
    time.sleep(0.3)
    return "baru"


def fetch_opt(url, path):
    try:
        return fetch(url, path)
    except urllib.error.HTTPError as e:
        return f"HTTP {e.code}"


def read(path):
    return path.read_text(encoding="utf8", errors="replace")


def clean(fragment):
    s = re.sub(r"<!--.*?-->", " ", fragment, flags=re.S)
    s = re.sub(r"<(script|style).*?</\1>", " ", s, flags=re.S)
    s = re.sub(r"</(p|div|li|tr|h\d)>", "\n", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s).replace("‑", "-")
    s = re.sub(r"[ \t\xa0]+", " ", s)
    s = re.sub(r"\n\s*\n+", "\n", s)
    return "\n".join(l.strip() for l in s.splitlines() if l.strip())


def page_text(path, starts):
    t = clean(read(path))
    cut = [t.find(m) for m in starts if t.find(m) >= 0]
    if cut:
        t = t[min(cut):]
    end = t.find("Last Update:")
    return t[:end].strip() if end >= 0 else t


def frac(whole, num, den):
    return int(whole) + (int(num) / int(den) if num else 0)


def target_range(text):
    m = re.search(r"(\d)(?:-(\d)/(\d))? to (\d)(?:-(\d)/(\d))? percent", text)
    return frac(*m.group(1, 2, 3)), frac(*m.group(4, 5, 6))


def first(pattern, text):
    m = re.search(pattern, text, re.S)
    return m.group(1) if m else ""


def meetings_from_calendar(cal, year):
    """Baris rapat di kalender. Rapat yang belum berlangsung punya tautan kosong."""
    s = cal[cal.find(f"{year} FOMC Meetings"):cal.find(f"{year - 1} FOMC Meetings")]
    out = []
    months = "January|February|March|April|May|June|July|August|September|October|November|December"
    parts = re.split(rf'(?=<div class="(?:fomc-meeting--shaded )?fomc-meeting__month[^>]*>\s*<strong>(?:{months}))', s)
    for p in parts[1:]:
        month = re.search(rf"({months})", p).group(1)
        days = re.search(r'fomc-meeting__date[^>]*>\s*([\d\-\*\(\)a-z ]+?)\s*<', p).group(1).strip()
        links = list(dict.fromkeys(re.findall(r'href="(/[^"]+)"', p)))
        rel = first(r"Released ([A-Z][a-z]+ \d{1,2}, \d{4})", p)
        out.append({"bulan": month, "hari": days, "links": links, "notulen_rilis": rel})
    return out


def parse_rows(table):
    rows = []
    for tr in re.findall(r"<tr.*?</tr>", table, re.S):
        cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S)
        rows.append([clean(re.sub(r"<sup.*?</sup>", "", c, flags=re.S)) for c in cells])
    return rows


def parse_sep(path, tag):
    h = read(path)
    tabs = re.findall(r"<table.*?</table>", h, re.S)
    rows = parse_rows(tabs[0])
    head = next(r for r in rows if r and r[0].startswith("20"))
    n = head.index("Longer run") + 1 if "Longer run" in head else len(head) // 3
    hz = head[:n]
    sep, cur = [], ""
    for r in rows:
        if len(r) != 1 + 3 * n or r[0] in ("", "Variable"):
            continue
        prior = "projection" in r[0]
        if not prior:
            cur = r[0]
        for i, label in enumerate(hz):
            med, ct, rg = r[1 + i], r[1 + n + i], r[1 + 2 * n + i]
            if not (med or ct or rg):
                continue
            ctl, cth = split_range(ct)
            rl, rh = split_range(rg)
            sep.append({"rapat_sep": tag, "edisi": r[0] if prior else "terbaru",
                        "variabel": cur, "horizon": label, "median": med,
                        "ct_bawah": ctl, "ct_atas": cth, "range_bawah": rl, "range_atas": rh})
    dot = []
    t = next(x for x in tabs if "Midpoint of target range" in x)
    rows = parse_rows(t)
    hz = rows[0][1:]
    for r in rows[1:]:
        for label, v in zip(hz, r[1:]):
            if v:
                dot.append({"rapat_sep": tag, "level": r[0], "horizon": label, "peserta": v})
    return sep, dot


def press_feed(raw, year):
    path = raw / "ne-press.json"
    path.unlink(missing_ok=True)
    fetch(f"{BASE}/json/ne-press.json", path)
    rows = []
    for x in json.loads(path.read_bytes().decode("utf-8-sig")):
        if "d" not in x or not x["d"].split()[0].endswith(str(year)):
            continue
        t = html.unescape(x["t"])
        if x["pt"] == "Monetary Policy" or "Federal Open Market Committee" in t:
            rows.append({"waktu_et": datetime.strptime(x["d"], "%m/%d/%Y %I:%M:%S %p").isoformat(" "),
                         "jenis": x["pt"], "judul": t, "url": BASE + x["l"]})
    return sorted(rows, key=lambda r: r["waktu_et"])


def split_range(s):
    p = re.split(r"[–-]", s)
    return (p[0], p[-1]) if s else ("", "")


def main():
    year = int(sys.argv[1]) if len(sys.argv) > 1 else 2026
    raw = ROOT / "raw" / str(year)
    teks = ROOT / "teks" / str(year)
    data = ROOT / "data"
    for d in (raw, teks, data):
        d.mkdir(parents=True, exist_ok=True)

    cal_path = raw / "fomccalendars.htm"
    cal_path.unlink(missing_ok=True)
    fetch(f"{BASE}/monetarypolicy/fomccalendars.htm", cal_path)
    cal = read(cal_path)

    rapat, sep_all, dot_all, inv = [], [], [], []
    for m in meetings_from_calendar(cal, year):
        ids = [re.search(r"(\d{8})", u).group(1) for u in m["links"] if re.search(r"\d{8}", u)]
        d = ids[0] if ids else ""
        row = {"bulan": m["bulan"], "hari": m["hari"], "sep": "*" in m["hari"],
               "tanggal_keputusan": "", "notulen_rilis": m["notulen_rilis"]}
        if not d:
            row["status"] = "belum berlangsung"
            rapat.append(row)
            continue
        links = list(m["links"])
        # Tautan transkrip hanya ada di halaman konferensi pers, dan kadang belum dipasang.
        links.append(f"/mediacenter/files/FOMCpresconf{d}.pdf")
        for u in links:
            name = u.rsplit("/", 1)[1]
            st = fetch_opt(BASE + u, raw / name)
            inv.append({"rapat": d, "berkas": name, "url": BASE + u, "status": st,
                        "ukuran": (raw / name).stat().st_size if (raw / name).exists() else 0})

        stmt = page_text(raw / f"monetary{d}a.htm", ["The Federal Open Market Committee approved", "Available indicators", "Recent indicators"])
        stmt = stmt.split("For media inquiries")[0].strip()
        impl = page_text(raw / f"monetary{d}a1.htm", ["Decisions Regarding Monetary Policy"])
        (teks / f"{d}_pernyataan.txt").write_text(stmt, encoding="utf8")
        (teks / f"{d}_implementasi.txt").write_text(impl, encoding="utf8")

        mins = ""
        if (raw / f"fomcminutes{d}.htm").exists():
            mins = page_text(raw / f"fomcminutes{d}.htm", ["Minutes of the Federal Open Market Committee"])
            (teks / f"{d}_notulen.txt").write_text(mins, encoding="utf8")
        trans = ""
        pdf = raw / f"FOMCpresconf{d}.pdf"
        if fitz and pdf.exists() and pdf.read_bytes()[:4] == b"%PDF":
            with fitz.open(pdf) as doc:
                trans = "\n".join(p.get_text() for p in doc)
            (teks / f"{d}_konferensi_pers.txt").write_text(trans, encoding="utf8")
        if (raw / f"fomcprojtabl{d}.htm").exists():
            (teks / f"{d}_proyeksi.txt").write_text(
                page_text(raw / f"fomcprojtabl{d}.htm", ["Summary of Economic Projections"]), encoding="utf8")
            sep, dot = parse_sep(raw / f"fomcprojtabl{d}.htm", d)
            sep_all += sep
            dot_all += dot
        if (raw / f"monetary{d}b.htm").exists():
            (teks / f"{d}_tujuan_jangka_panjang.txt").write_text(
                page_text(raw / f"monetary{d}b.htm", ["The Federal Open Market Committee, at its annual"]), encoding="utf8")

        stmt = re.sub(r"[^\S\n]", " ", stmt)   # spasi khusus (Des 2026: U+202F) -> spasi biasa; pola ASCII saja
        low, high = target_range(first(r"(?:target range for the federal funds rate (?:at|by 1/4 percentage point to|by \S+ percentage point to) )([^.]*percent)", stmt))
        vote = first(r"by a (\d+ ?[–-] ?\d+) vote", stmt)
        v_for = first(r"Voting for this action\s*:\s*(.*?)\.\n", mins)
        v_against = first(r"Voting against this action\s*:\s*(.*?)\s*\.\n", mins)
        n_for = len(re.split(r",\s*(?:and\s+)?", v_for)) if v_for else ""
        against_sent = first(r"(Voting against (?:this|the monetary policy) action w[^\n]*)", stmt)
        if vote:
            ya, tidak = [int(x) for x in re.split(r" ?[–-] ?", vote)]
        else:
            names = first(r"Voting for the monetary policy action were (.*?)\. Voting", stmt)
            ya = len(re.split(r";\s*(?:and\s+)?", names))
            siapa = re.sub(r", who [^;.]*", "", re.sub(r"^.*? (?:were|was) ", "", against_sent))
            tidak = len(re.split(r"[,;]\s*(?:and\s+)?|\s+and\s+", siapa.rstrip(".")))

        rc = " ".join(re.findall(r"(?:CHAIR(?:MAN)?) [A-Z]+", trans)[:1])
        row.update({
            "status": "selesai",
            "tanggal_keputusan": datetime.strptime(d, "%Y%m%d").date().isoformat(),
            "aksi": first(r"decided to (raise|lower|maintain)", stmt),
            "bawah": low, "atas": high,
            "iorb": first(r"reserve balances (?:at|to) ([\d.]+) percent", impl),
            "primary_credit": first(r"primary credit rate[^.]*?(?:level of|to) ([\d.]+) percent", impl),
            "srf": first(r"standing overnight repurchase agreement operations at a rate of ([\d.]+?) percent", impl),
            "on_rrp": first(r"reverse repurchase agreement operations at an offering rate of ([\d.]+?) percent", impl),
            "suara_setuju": ya, "suara_menolak": tidak,
            "penentang": re.sub(r"^Voting against [^:]*? (?:were|was) ", "", against_sent),
            "pemilih": v_for,
            "ketua_konpers": rc,
            "n_nama_notulen": n_for,
            "pembelian_balance_sheet": first(r"\n((?:When appropriate, increase|Increase)[^\n]*)", impl),
            "kata_inflasi": first(r"(Inflation (?:remains|is)[^.]*\.)", stmt),
        })
        rapat.append(row)

    def write(name, rows):
        fields = list(dict.fromkeys(k for r in rows for k in r))
        with open(data / f"fomc_{year}_{name}.csv", "w", newline="", encoding="utf8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)

    write("rapat", rapat)
    write("sep", sep_all)
    write("dot", dot_all)
    write("dokumen", inv)
    write("rilis", press_feed(raw, year))
    print(f"{len(rapat)} rapat, {len(inv)} dokumen, {len(sep_all)} baris SEP, {len(dot_all)} baris dot")


if __name__ == "__main__":
    main()
