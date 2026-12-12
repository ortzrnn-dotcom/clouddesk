#!/usr/bin/env python3
"""
Bangun ulang riwayat kurva Treasury ke data/curve_history.csv.

XML Treasury memuat SELURUH tahun berjalan, jadi file ini bisa dibangun ulang
dari nol kapan saja — itu yang membuat riwayat kurva menyembuhkan diri sendiri
walaupun Mac mati berhari-hari. Idempoten: aman dijalankan berulang.

Terpisah dari snapshots.csv secara sengaja. snapshots.csv = keadaan pasar saat
run (termasuk futures/ETF yang tidak bisa di-backfill). curve_history.csv =
deret kurva harian murni, satu baris per tanggal, tanpa kolom kosong.

    python3 backfill.py              # tahun berjalan
    python3 backfill.py --from 2003  # sejak awal kurva real (2003)
"""

import argparse
import csv
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from macro_inti import _get, _parse_curve, PAR_FIELDS, REAL_FIELDS, TREASURY_XML  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "curve_history.csv")

PAR_ORDER = ["1M", "3M", "6M", "1Y", "2Y", "3Y", "5Y", "7Y", "10Y", "20Y", "30Y"]
REAL_ORDER = ["5Y", "7Y", "10Y", "20Y", "30Y"]
BE_ORDER = ["5Y", "7Y", "10Y", "20Y", "30Y"]


def year_rows(year, dataset, fields):
    try:
        return _parse_curve(_get(TREASURY_XML.format(dataset=dataset, year=year)), fields)
    except Exception as e:  # noqa: BLE001
        print("  ! {} {}: {}".format(year, dataset, e), file=sys.stderr)
        return []


def build(start_year, end_year):
    par, real = {}, {}
    for y in range(start_year, end_year + 1):
        p = year_rows(y, "daily_treasury_yield_curve", PAR_FIELDS)
        r = year_rows(y, "daily_treasury_real_yield_curve", REAL_FIELDS)
        par.update(dict(p))
        real.update(dict(r))
        print("  {}: {} hari nominal, {} hari real".format(y, len(p), len(r)))

    rows = []
    for d in sorted(par):
        p, r = par[d], real.get(d, {})
        row = {"curve_date": d}
        for t in PAR_ORDER:
            if t in p:
                row["nom_" + t] = p[t]
        for t in REAL_ORDER:
            if t in r:
                row["real_" + t] = r[t]
        for t in BE_ORDER:
            if t in p and t in r:
                row["be_" + t] = round(p[t] - r[t], 4)
        if "2Y" in p and "10Y" in p:
            row["spread_2s10s_bp"] = round((p["10Y"] - p["2Y"]) * 100, 1)
        rows.append(row)
    return rows


def main():
    now = datetime.now().year
    ap = argparse.ArgumentParser(description="Backfill riwayat kurva Treasury")
    ap.add_argument("--from", dest="start", type=int, default=now,
                    help="tahun awal (default: tahun berjalan; kurva real mulai 2003)")
    ap.add_argument("--to", dest="end", type=int, default=now)
    a = ap.parse_args()

    if a.start < 2003:
        print("Kurva real Treasury baru ada sejak 2003; tahun awal disesuaikan.", file=sys.stderr)
        a.start = 2003

    print("Mengambil {}–{} dari home.treasury.gov ...".format(a.start, a.end))
    rows = build(a.start, a.end)
    if not rows:
        sys.exit("Tidak ada data terambil.")

    cols = (["curve_date"]
            + ["nom_" + t for t in PAR_ORDER]
            + ["real_" + t for t in REAL_ORDER]
            + ["be_" + t for t in BE_ORDER]
            + ["spread_2s10s_bp"])
    present = [c for c in cols if any(c in r for r in rows)]

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=present, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    with_be = sum(1 for r in rows if "be_10Y" in r)
    print("\ncurve_history.csv: {} baris  ({} → {})".format(
        len(rows), rows[0]["curve_date"], rows[-1]["curve_date"]))
    print("  {} baris punya breakeven 10Y; {} hanya nominal (real belum terbit)".format(
        with_be, len(rows) - with_be))
    return 0


if __name__ == "__main__":
    sys.exit(main())
