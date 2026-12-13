#!/usr/bin/env python3
"""Cadangan FRED tanpa kunci: unduhan CSV publik fredgraph.csv (tombol Download di situs FRED).

Dipakai ringkas.py HANYA kalau FRED_API_KEY tidak ada. Menulis data/econ/fred.csv
dengan format yang sama persis dengan econ.py (series_id, series_name, dimension,
date, value) dan jumlah observasi yang sama per seri.

Catatan teknis (diuji 13 Des 2026): User-Agent bergaya browser justru di-timeout oleh
CDN FRED; User-Agent bawaan Python lolos (±10 dtk per seri). Jangan "diperbaiki" ke UA browser.
Seri yang gagal ditarik mempertahankan baris lamanya — prinsip sama dengan econ.py.
"""

import csv
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from econ import FRED_SERIES, ECON, read_fred_csv, write_csv, log_release  # noqa: E402

URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=%s&cosd=%s"


def tarik(sid, n):
    mulai = date(date.today().year - 4, 1, 1).isoformat()
    akhir = None
    for i in range(3):
        try:
            with urllib.request.urlopen(URL % (sid, mulai), timeout=45) as r:
                teks = r.read().decode("utf-8", "replace")
            rows = list(csv.reader(teks.splitlines()))
            obs = []
            for row in rows[1:]:
                if len(row) >= 2 and row[1] not in ("", "."):
                    try:
                        obs.append({"date": row[0], "value": float(row[1])})
                    except ValueError:
                        pass
            if not obs:
                raise RuntimeError("CSV tanpa observasi terpakai")
            return obs[-n:]
        except Exception as e:  # noqa: BLE001
            akhir = e
            time.sleep(3 * (i + 1))
    raise akhir


def main():
    os.makedirs(ECON, exist_ok=True)
    path = os.path.join(ECON, "fred.csv")
    hasil, gagal = {}, []
    with ThreadPoolExecutor(max_workers=4) as ex:
        fut = {sid: ex.submit(tarik, sid, n) for sid, (_nm, _dim, n) in FRED_SERIES.items()}
        for sid, f in fut.items():
            try:
                hasil[sid] = f.result()
            except Exception as e:  # noqa: BLE001
                print("  ! FRED CSV %s: %s" % (sid, e), file=sys.stderr)
                gagal.append(sid)

    lama = read_fred_csv(path) if gagal else {}
    rows = []
    for sid, (name, dim, _n) in FRED_SERIES.items():
        obs = hasil.get(sid) or lama.get(sid)
        if sid in gagal and lama.get(sid):
            log_release("DATA LAMA  %s (%s): CSV gagal ditarik, memakai fred.csv sebelumnya" % (name, sid))
        for o in obs or []:
            rows.append({"series_id": sid, "series_name": name, "dimension": dim,
                         "date": o["date"], "value": o["value"]})
    if rows:
        write_csv(path, rows, ["series_id", "series_name", "dimension", "date", "value"])
    print("  FRED CSV : %d/%d seri segar, %d observasi%s" % (
        len(hasil), len(FRED_SERIES), len(rows), ("  [gagal: %s]" % ", ".join(gagal)) if gagal else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
