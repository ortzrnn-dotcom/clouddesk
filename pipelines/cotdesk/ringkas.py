#!/usr/bin/env python3
"""Ringkas keluaran cot.py jadi satu JSON kecil untuk dashboard.

Membaca export/cot_gold_<report>_wide.csv (ditulis cot.py tiap run) dan menulis
site/data/cot.json: tabel rilis terakhir + seri 3 tahun untuk grafik.
Stdlib saja.
"""

import csv
import json
import os
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
EXPORT = os.path.join(HERE, "export")
OUT = os.path.join(ROOT, "site", "data", "cot.json")

WEEKS = 156  # 3 tahun cukup untuk grafik; riwayat penuh tetap di cache Actions

REPORTS = {
    "disagg_combined": {
        "judul": "Disaggregated · Futures + Options",
        "kategori": [("mm", "Managed money"), ("swap", "Swap dealer"),
                     ("prod", "Producer/merchant"), ("other", "Other reportable"),
                     ("nonrept", "Non-reportable")],
        "index_on": "mm_net",
    },
    "legacy_combined": {
        "judul": "Legacy · Futures + Options",
        "kategori": [("noncomm", "Non-commercial"), ("comm", "Commercial"),
                     ("nonrept", "Non-reportable")],
        "index_on": "noncomm_net",
    },
}


def num(s):
    if s in ("", None):
        return None
    try:
        v = float(s)
    except ValueError:
        return None
    return int(v) if v.is_integer() else round(v, 2)


def baca(report):
    path = os.path.join(EXPORT, "cot_gold_%s_wide.csv" % report)
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [{k: (v if k == "report_date" else num(v)) for k, v in r.items()}
                for r in csv.DictReader(f)]


def ringkas(report, cfg):
    rows = baca(report)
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
    seri_kolom = ["oi", idx, idx + "_index_1y", idx + "_index_3y"] + \
                 [k + "_net" for k, _ in cfg["kategori"]]
    ekor = rows[-WEEKS:]
    return {
        "judul": cfg["judul"],
        "report_date": cur["report_date"],
        "oi": cur.get("oi"), "chg_oi": cur.get("chg_oi"),
        "index_on": idx,
        "index_1y": cur.get(idx + "_index_1y"),
        "index_3y": cur.get(idx + "_index_3y"),
        "tabel": tabel,
        "seri": {
            "tanggal": [r["report_date"] for r in ekor],
            **{k: [r.get(k) for r in ekor] for k in dict.fromkeys(seri_kolom)},
        },
        "minggu_riwayat": len(rows),
        "mulai": rows[0]["report_date"],
    }


def main():
    hasil = {k: ringkas(k, v) for k, v in REPORTS.items()}
    hasil = {k: v for k, v in hasil.items() if v}
    if not hasil:
        print("ringkas: tidak ada CSV wide di %s" % EXPORT, file=sys.stderr)
        return 1
    out = {
        "nama": "COT emas (CFTC)",
        "kontrak": "GOLD - COMEX (088691)",
        "dibuat_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sumber": "publicreporting.cftc.gov",
        "catatan": "Rilis Jumat 15:30 ET untuk posisi Selasa (lag 3 hari). "
                   "COT index >80 crowded long, <20 crowded short. Catatan saja, bukan panutan arah.",
        "laporan": hasil,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".tmp"
    with open(tmp, "w") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, OUT)
    print("ringkas: %s · %s · %d B" % (
        OUT, ", ".join("%s %s" % (k, v["report_date"]) for k, v in hasil.items()),
        os.path.getsize(OUT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
