#!/usr/bin/env python3
"""Gabungkan snapshot macro_inti.py + riwayat kurva backfill.py jadi site/data/macro.json.

Jalankan backfill.py dulu (menulis data/curve_history.csv). Skrip ini memanggil
macro_inti.py sendiri. Stdlib saja.
"""

import csv
import json
import os
import subprocess
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
HIST = os.path.join(HERE, "data", "curve_history.csv")
OUT = os.path.join(ROOT, "site", "data", "macro.json")

HARI = 260          # ±1 tahun bursa untuk grafik dan persentil
PAR = ["1M", "3M", "6M", "1Y", "2Y", "3Y", "5Y", "7Y", "10Y", "20Y", "30Y"]
REAL = ["5Y", "7Y", "10Y", "20Y", "30Y"]
UTAMA = [  # (kunci, label, satuan)
    ("real_10Y", "Real yield 10Y (TIPS)", "%"),
    ("be_10Y", "Breakeven 10Y", "%"),
    ("nom_10Y", "Nominal 10Y", "%"),
    ("spread_2s10s_bp", "Kurva 2s10s", "bp"),
]


def angka(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def baca_riwayat():
    if not os.path.exists(HIST):
        return []
    with open(HIST) as f:
        return [{k: (v if k == "curve_date" else angka(v)) for k, v in r.items()}
                for r in csv.DictReader(f)]


def persentil(seri, v):
    xs = [x for x in seri if x is not None]
    if not xs or v is None:
        return None
    return round(100.0 * sum(1 for x in xs if x <= v) / len(xs), 0)


def main():
    p = subprocess.run([sys.executable, os.path.join(HERE, "macro_inti.py")],
                       capture_output=True, text=True, timeout=180)
    if p.returncode != 0:
        print("macro_inti gagal:", p.stderr[-2000:], file=sys.stderr)
        return 1
    hasil = json.loads(p.stdout)
    snap, errors = hasil["snapshot"], hasil.get("errors", {})

    rows = baca_riwayat()[-HARI:]
    if not rows:
        print("ringkas: curve_history.csv kosong — jalankan backfill.py dulu", file=sys.stderr)
        return 1
    cur = rows[-1]

    def selisih(k, n):
        if len(rows) <= n or cur.get(k) is None or rows[-1 - n].get(k) is None:
            return None
        return round(cur[k] - rows[-1 - n][k], 4)

    tiles = []
    for k, lab, sat in UTAMA:
        seri = [r.get(k) for r in rows]
        tiles.append({"kunci": k, "label": lab, "satuan": sat, "nilai": cur.get(k),
                      "d1": selisih(k, 1), "d20": selisih(k, 20),
                      "persentil_1y": persentil(seri, cur.get(k))})

    prev = rows[-2] if len(rows) > 1 else {}
    kurva = {
        "tanggal": cur["curve_date"], "tanggal_sebelum": prev.get("curve_date"),
        "nominal": [{"tenor": t, "nilai": cur.get("nom_" + t), "sebelum": prev.get("nom_" + t)} for t in PAR],
        "real": [{"tenor": t, "nilai": cur.get("real_" + t), "breakeven": cur.get("be_" + t)} for t in REAL],
    }

    out = {
        "nama": "Makro & bunga",
        "dibuat_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sumber": "home.treasury.gov (kurva T+0) · markets.newyorkfed.org · Yahoo (CME futures, ETF)",
        "catatan": "Kurva Treasury terbit ±15.30 ET (T+0). Peluang kenaikan bunga dari ZQ hanya sah "
                   "kalau hike_prob_ok = 1; SR3 mencakup lebih dari satu FOMC jadi tidak dipakai.",
        "curve_date": cur["curve_date"],
        "tiles": tiles,
        "kurva": kurva,
        "kebijakan": {
            "effr": snap.get("effr"), "sofr": snap.get("sofr"),
            "impl_ZQ": snap.get("impl_ZQ"), "impl_SR3": snap.get("impl_SR3"),
            "zq_asof": snap.get("fut_ZQ_asof"),
            "hike_prob": snap.get("hike_prob"), "hike_prob_ok": snap.get("hike_prob_ok"),
            "hike_prob_note": snap.get("hike_prob_note"),
        },
        "nyfed": {k: snap.get(k) for k in ("effr", "sofr", "obfr", "bgcr", "tgcr")},
        "futures": {k[4:]: snap[k] for k in snap if k.startswith("fut_") and not k.endswith(("_live", "_asof"))},
        "etf": {k[4:]: snap[k] for k in snap if k.startswith("etf_")},
        "seri": {
            "tanggal": [r["curve_date"] for r in rows],
            **{k: [r.get(k) for r in rows] for k, _l, _s in UTAMA},
        },
        "errors": errors,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".tmp"
    with open(tmp, "w") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, OUT)
    print("ringkas: %s · kurva %s · %d hari · %d B · error: %s" % (
        OUT, cur["curve_date"], len(rows), os.path.getsize(OUT), ", ".join(errors) or "-"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
