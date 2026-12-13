#!/usr/bin/env python3
"""Recap harga dari Yahoo Finance -> site/data/harga.json.

Emas: COMEX GC=F (futures kontrak terdekat, BUKAN spot XAUUSD broker; selisihnya basis
futures + jam tutup). Ditambah perak, DXY, UST 10Y, S&P 500, WTI untuk konteks.
Hanya angka: tidak ada sinyal atau rekomendasi. Stdlib saja.
"""

import json
import os
import sys
import urllib.parse
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "site", "data", "harga.json")
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "macrodesk"))
from macro_inti import _get, _safe  # noqa: E402

WIB = ZoneInfo("Asia/Jakarta")
ASET = [  # simbol, nama, satuan, jenis perubahan ("pct" atau "bp" untuk imbal hasil)
    ("GC=F", "Emas (COMEX)", "$/oz", "pct"),
    ("SI=F", "Perak (COMEX)", "$/oz", "pct"),
    ("DX-Y.NYB", "Indeks dolar (DXY)", "indeks", "pct"),
    ("^TNX", "UST 10Y", "%", "bp"),
    ("^GSPC", "S&P 500", "indeks", "pct"),
    ("CL=F", "Minyak WTI", "$/bbl", "pct"),
]


def tarik(sym):
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/%s?range=2y&interval=1d"
           % urllib.parse.quote(sym))
    r = json.loads(_get(url))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    bar = []
    for i, t in enumerate(r.get("timestamp") or []):
        o, h, l, c = (q[k][i] for k in ("open", "high", "low", "close"))
        if None in (o, h, l, c):
            continue
        # Tanggal bar = tanggal bursa (zona waktu bursa dari meta), bukan UTC.
        off = r["meta"].get("gmtoffset", 0)
        tg = datetime.fromtimestamp(t + off, timezone.utc).strftime("%Y-%m-%d")
        if bar and bar[-1]["t"] == tg:
            bar[-1] = {"t": tg, "o": o, "h": h, "l": l, "c": c}
        else:
            bar.append({"t": tg, "o": o, "h": h, "l": l, "c": c})
    m = r["meta"]
    waktu = m.get("regularMarketTime")
    return bar, (datetime.fromtimestamp(waktu, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if waktu else None)


def ubah(bar, n, jenis):
    if len(bar) <= n:
        return None
    a, b = bar[-1 - n]["c"], bar[-1]["c"]
    return round((b - a) * 100, 1) if jenis == "bp" else round(100.0 * (b / a - 1), 2)


def ubah_ytd(bar, jenis):
    th = bar[-1]["t"][:4]
    akhir_lalu = [x for x in bar if x["t"][:4] < th]
    if not akhir_lalu:
        return None
    a, b = akhir_lalu[-1]["c"], bar[-1]["c"]
    return round((b - a) * 100, 1) if jenis == "bp" else round(100.0 * (b / a - 1), 2)


def atr(bar, n=14):
    tr = [max(x["h"] - x["l"], abs(x["h"] - p["c"]), abs(x["l"] - p["c"])) for p, x in zip(bar[:-1], bar[1:])]
    return round(sum(tr[-n:]) / n, 2) if len(tr) >= n else None


def ma(bar, n):
    return round(sum(x["c"] for x in bar[-n:]) / n, 2) if len(bar) >= n else None


def main():
    errors, aset, emas = [], [], None
    for sym, nama, sat, jenis in ASET:
        hasil, err = _safe(tarik, sym)
        if err or not hasil or len(hasil[0]) < 2:
            errors.append("%s: %s" % (sym, err or "data kosong"))
            continue
        bar, waktu = hasil
        aset.append({"sym": sym, "nama": nama, "satuan": sat, "jenis": jenis, "nilai": round(bar[-1]["c"], 3),
                     "tanggal": bar[-1]["t"], "waktu_utc": waktu,
                     "d1": ubah(bar, 1, jenis), "d5": ubah(bar, 5, jenis), "d21": ubah(bar, 21, jenis),
                     "ytd": ubah_ytd(bar, jenis)})
        if sym == "GC=F":
            setahun = bar[-252:]
            emas = {
                "bar": [dict(x, o=round(x["o"], 2), h=round(x["h"], 2), l=round(x["l"], 2), c=round(x["c"], 2),
                             rentang=round(x["h"] - x["l"], 2)) for x in bar[-10:]][::-1],
                "atr14": atr(bar), "ma50": ma(bar, 50), "ma200": ma(bar, 200),
                "ret_12b": round(100.0 * (bar[-1]["c"] / bar[-253]["c"] - 1), 2) if len(bar) > 252 else None,
                "tinggi_52m": round(max(x["h"] for x in setahun), 2), "rendah_52m": round(min(x["l"] for x in setahun), 2),
                "seri": {"tanggal": [x["t"] for x in setahun], "nilai": [round(x["c"], 2) for x in setahun]},
            }

    out = {
        "nama": "Harga",
        "dibuat_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sumber": "Yahoo Finance (chart API, harian)",
        "catatan": "Emas = futures COMEX kontrak terdekat (GC=F), bukan spot XAUUSD broker: selisih basis dan jam tutup "
                   "membuat angkanya tidak sama dengan MT5/TradingView. Bar terakhir bisa belum final selama pasar buka. "
                   "Pergantian kontrak (roll) bisa membuat lompatan satu hari.",
        "aset": aset,
        "emas": emas,
        "errors": errors,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".tmp"
    with open(tmp, "w") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, OUT)
    print("ringkas: %s · %d B · %d aset · error: %s" % (OUT, os.path.getsize(OUT), len(aset), "; ".join(errors) or "-"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
