#!/usr/bin/env python3
"""Ringkas keluaran cot.py jadi satu JSON kecil untuk dashboard.

Membaca export/cot_<pasar>_<report>_wide.csv (ditulis cot.py tiap run) dan
menulis site/data/cot.json: tabel rilis terakhir tiap pasar (emas + mata uang)
dan seri 3 tahun kelompok utama untuk grafik.
Kunci `kontrak` dan `laporan` di tingkat atas tetap berisi emas, supaya tab
Ringkasan yang membacanya tidak perlu diubah.
Stdlib saja.
"""

import csv
import json
import os
import sys
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
EXPORT = os.path.join(HERE, "export")
OUT = os.path.join(ROOT, "site", "data", "cot.json")

WEEKS = 156  # minggu kalender: 3 tahun cukup untuk grafik; riwayat penuh tetap di cache Actions

REPORTS = {
    "disagg_combined": {
        "judul": "Disaggregated · Futures + Options",
        "kategori": [("mm", "Managed money"), ("swap", "Swap dealer"),
                     ("prod", "Producer/merchant"), ("other", "Other reportable"),
                     ("nonrept", "Non-reportable")],
        "index_on": "mm_net",
    },
    "tff_combined": {
        "judul": "Traders in Financial Futures · Futures + Options",
        "kategori": [("lev", "Leveraged funds"), ("am", "Asset manager"),
                     ("dealer", "Dealer"), ("other", "Other reportable"),
                     ("nonrept", "Non-reportable")],
        "index_on": "lev_net",
    },
    "legacy_combined": {
        "judul": "Legacy · Futures + Options",
        "kategori": [("noncomm", "Non-commercial"), ("comm", "Commercial"),
                     ("nonrept", "Non-reportable")],
        "index_on": "noncomm_net",
    },
}

# (id di cot.py, label, kontrak CFTC, laporan utama, arti net positif)
PASAR = [
    ("gold", "Emas", "GOLD - COMEX (088691)", "disagg_combined", "net positif = long emas"),
    ("usd", "USD (indeks)", "USD INDEX - ICE (098662)", "tff_combined", "net positif = long dolar AS terhadap sekeranjang mata uang"),
    ("eur", "EUR", "EURO FX - CME (099741)", "tff_combined", "net positif = long EUR / short USD"),
    ("gbp", "GBP", "BRITISH POUND - CME (096742)", "tff_combined", "net positif = long GBP / short USD"),
    ("jpy", "JPY", "JAPANESE YEN - CME (097741)", "tff_combined", "net positif = long JPY / short USD"),
    ("aud", "AUD", "AUSTRALIAN DOLLAR - CME (232741)", "tff_combined", "net positif = long AUD / short USD"),
    ("nzd", "NZD", "NZ DOLLAR - CME (112741)", "tff_combined", "net positif = long NZD / short USD"),
    ("chf", "CHF", "SWISS FRANC - CME (092741)", "tff_combined", "net positif = long CHF / short USD"),
    ("cad", "CAD", "CANADIAN DOLLAR - CME (090741)", "tff_combined", "net positif = long CAD / short USD"),
]


def num(s):
    if s in ("", None):
        return None
    try:
        v = float(s)
    except ValueError:
        return None
    return int(v) if v.is_integer() else round(v, 2)


def baca(pasar, report):
    path = os.path.join(EXPORT, "cot_%s_%s_wide.csv" % (pasar, report))
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [{k: (v if k == "report_date" else num(v)) for k, v in r.items()}
                for r in csv.DictReader(f)]


def ringkas(pasar, report, dengan_seri):
    cfg = REPORTS[report]
    rows = baca(pasar, report)
    if not rows:
        return None
    cur, prev = rows[-1], (rows[-2] if len(rows) > 1 else {})
    tabel = []
    for kode, nama in cfg["kategori"]:
        net = cur.get(kode + "_net")
        if net is None:
            continue
        pnet = prev.get(kode + "_net")
        tabel.append({
            "kode": kode, "nama": nama,
            "long": cur.get(kode + "_long"), "short": cur.get(kode + "_short"),
            "net": net, "pct_oi": cur.get("pct_oi_%s_net" % kode),
            "chg_net": (net - pnet) if pnet is not None else None,
        })
    idx = cfg["index_on"]
    out = {
        "judul": cfg["judul"],
        "report_date": cur["report_date"],
        "oi": cur.get("oi"), "chg_oi": cur.get("chg_oi"),
        "index_on": idx,
        "index_1y": cur.get(idx + "_index_1y"),
        "index_3y": cur.get(idx + "_index_3y"),
        "tabel": tabel,
        "laporan_riwayat": len(rows),
        "mulai": rows[0]["report_date"],
    }
    if dengan_seri:
        # Seri hanya untuk laporan utama: grafik panel memakai kelompok utama saja.
        kolom = ["oi", idx, idx + "_index_1y", idx + "_index_3y"] + \
                [k + "_net" for k, _ in cfg["kategori"]]
        batas = (date.fromisoformat(cur["report_date"]) - timedelta(weeks=WEEKS)).isoformat()
        ekor = [r for r in rows if r["report_date"] > batas]
        out["seri"] = {
            "tanggal": [r["report_date"] for r in ekor],
            **{k: [r.get(k) for r in ekor] for k in dict.fromkeys(kolom)},
        }
    return out


def main():
    pasar = []
    for pid, label, kontrak, utama, arah in PASAR:
        laporan = {}
        for report in (utama, "legacy_combined"):
            r = ringkas(pid, report, report == utama)
            if r:
                laporan[report] = r
        if utama in laporan:
            pasar.append({"id": pid, "label": label, "kontrak": kontrak,
                          "utama": utama, "arah": arah, "laporan": laporan})
    emas = next((p for p in pasar if p["id"] == "gold"), None)
    if not emas:
        print("ringkas: CSV wide emas tidak ada di %s" % EXPORT, file=sys.stderr)
        return 1
    hilang = [p[0] for p in PASAR if p[0] not in {x["id"] for x in pasar}]
    out = {
        "nama": "COT emas & mata uang (CFTC)",
        "kontrak": emas["kontrak"],
        "dibuat_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sumber": "publicreporting.cftc.gov",
        "catatan": "Terbit dua kali sepekan (Rabu dan Jumat 15:30 ET). Index memakai jendela 52 dan 156 minggu kalender. "
                   "COT index >80 crowded long, <20 crowded short. Catatan saja, bukan panutan arah.",
        "laporan": emas["laporan"],   # emas, dibaca tab Ringkasan
        "pasar": pasar,
    }
    if hilang:
        out["errors"] = ["pasar belum ada datanya: " + ", ".join(hilang)]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".tmp"
    with open(tmp, "w") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, OUT)
    print("ringkas: %s · %s · %d B" % (
        OUT, ", ".join("%s %s" % (p["id"], p["laporan"][p["utama"]]["report_date"]) for p in pasar),
        os.path.getsize(OUT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
