#!/usr/bin/env python3
"""
macrodesk — daily rates / real-yield / inflation-expectation desk.

Menggantikan FRED (T+1) dengan sumber T+0 dan real-time:
  * US Treasury daily par + real yield curve   -> T+0, ~15:30 ET
  * NY Fed reference rates (SOFR/EFFR/OBFR)    -> T+1 08:00 ET (fixing, tidak bisa lebih cepat)
  * CME futures via Yahoo (ZQ/SR3/UST)         -> live ~23 jam
  * TIPS ETF proxies                            -> live intraday

Versi cloud (clouddesk): bagian inti macrodesk.py disalin APA ADANYA — fetch,
hike_probability, flatten, collect. Render terminal dan snapshot CSV dibuang;
keluarannya hanya JSON ke stdout. Sumber asli: ~/TC/macrodesk/macrodesk.py.
Stdlib-only. Tidak butuh pip install.
"""

import argparse
import csv
import json
import os
import sys
import time
import urllib.request
import urllib.error
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from xml.etree import ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(HERE, "data")
SNAPSHOT_CSV = os.path.join(DATA_DIR, "snapshots.csv")

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 macrodesk/1.0"
TIMEOUT = 25

NS = {
    "a": "http://www.w3.org/2005/Atom",
    "m": "http://schemas.microsoft.com/ado/2007/08/dataservices/metadata",
    "d": "http://schemas.microsoft.com/ado/2007/08/dataservices",
}

TREASURY_XML = (
    "https://home.treasury.gov/resource-center/data-chart-center/"
    "interest-rates/pages/xml?data={dataset}&field_tdr_date_value={year}"
)

# Tenor yang punya padanan di kedua kurva -> bisa dihitung breakeven
BE_TENORS = ["5Y", "7Y", "10Y", "20Y", "30Y"]

PAR_FIELDS = {
    "BC_1MONTH": "1M", "BC_3MONTH": "3M", "BC_6MONTH": "6M",
    "BC_1YEAR": "1Y", "BC_2YEAR": "2Y", "BC_3YEAR": "3Y", "BC_5YEAR": "5Y",
    "BC_7YEAR": "7Y", "BC_10YEAR": "10Y", "BC_20YEAR": "20Y", "BC_30YEAR": "30Y",
}
REAL_FIELDS = {
    "TC_5YEAR": "5Y", "TC_7YEAR": "7Y", "TC_10YEAR": "10Y",
    "TC_20YEAR": "20Y", "TC_30YEAR": "30Y",
}

# Futures: (yahoo symbol, label, is_rate_contract)
FUTURES = [
    ("ZQ=F",  "ZQ  30D Fed Funds", True),
    ("SR3=F", "SR3 3M SOFR",       True),
    ("ZT=F",  "ZT  2Y UST",        False),
    ("ZF=F",  "ZF  5Y UST",        False),
    ("ZN=F",  "ZN  10Y UST",       False),
    ("TN=F",  "TN  Ultra 10Y",     False),
    ("ZB=F",  "ZB  30Y UST",       False),
]

ETFS = [
    ("TIP",  "TIP   TIPS 1-10y+"),
    ("LTPZ", "LTPZ  TIPS 15y+"),
    ("IEF",  "IEF   UST 7-10y"),
    ("RINF", "RINF  Breakeven 30y"),
]


# ---------------------------------------------------------------- http

def _get(url, raw=False, tries=3):
    """Ambil dengan percobaan ulang untuk kegagalan sementara.

    Kegagalan DNS setelah Mac bangun bersifat sementara dan mengenai SEMUA host
    sekaligus (terlihat 2026-09-23/24: 14 dari 14 sumber gagal serentak dengan
    'nodename nor servname provided'). Satu percobaan ulang singkat mengubahnya
    dari run gagal total menjadi jeda beberapa detik.
    """
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                body = r.read()
            return body if raw else body.decode("utf-8", "replace")
        except urllib.error.HTTPError:
            raise                      # 4xx/5xx nyata — jangan ulangi
        except Exception as e:         # noqa: BLE001  DNS, timeout, reset
            last = e
            if i < tries - 1:
                time.sleep(2 * (i + 1))
    raise last


def _safe(fn, *a, **kw):
    """Jalankan fetch; kembalikan (hasil, error_string)."""
    try:
        return fn(*a, **kw), None
    except Exception as e:  # noqa: BLE001 - satu sumber gagal tidak boleh mematikan dashboard
        return None, "{}: {}".format(type(e).__name__, e)


# ---------------------------------------------------------------- treasury

def _parse_curve(xml_text, fields):
    """Kembalikan list of (date, {tenor: yield}) terurut menaik."""
    root = ET.fromstring(xml_text)
    rows = []
    for entry in root.findall("a:entry", NS):
        props = entry.find("a:content/m:properties", NS)
        if props is None:
            continue
        dnode = props.find("d:NEW_DATE", NS)
        if dnode is None or not dnode.text:
            continue
        date = dnode.text[:10]
        vals = {}
        for tag, tenor in fields.items():
            n = props.find("d:" + tag, NS)
            if n is not None and n.text not in (None, ""):
                try:
                    vals[tenor] = float(n.text)
                except ValueError:
                    pass
        if vals:
            rows.append((date, vals))
    rows.sort(key=lambda r: r[0])
    return rows


def fetch_curve(dataset, fields):
    year = datetime.now(timezone.utc).year
    rows = _parse_curve(_get(TREASURY_XML.format(dataset=dataset, year=year)), fields)
    if len(rows) < 2:  # awal Januari: ambil tahun sebelumnya juga
        prev = _parse_curve(_get(TREASURY_XML.format(dataset=dataset, year=year - 1)), fields)
        rows = prev + rows
    if not rows:
        raise RuntimeError("kurva {} kosong".format(dataset))
    return rows[-1], (rows[-2] if len(rows) > 1 else rows[-1])


# ---------------------------------------------------------------- ny fed

def fetch_nyfed():
    data = json.loads(_get("https://markets.newyorkfed.org/api/rates/all/latest.json"))
    out = {}
    for r in data.get("refRates", []):
        t = r.get("type")
        if t and r.get("percentRate") is not None:
            out[t] = {
                "date": r.get("effectiveDate"),
                "rate": r["percentRate"],
                "volume_bn": r.get("volumeInBillions"),
                "target_from": r.get("targetRateFrom"),
                "target_to": r.get("targetRateTo"),
            }
    return out


# ---------------------------------------------------------------- yahoo

def _roll_check(ser):
    """Deteksi kontrak yang 'pinned' menjelang expiry lalu di-roll.

    Front-month ZQ konvergen ke rata-rata EFFR realized bulan berjalan, jadi
    harganya datar berhari-hari lalu melompat saat Yahoo pindah ke kontrak
    berikutnya. Delta yang melintasi roll itu artefak, bukan pergerakan pasar.
    """
    closes = [c for _d, c in ser]
    if len(closes) < 6:
        return {"thin": True, "n": len(closes)}
    prior = closes[-6:-1]
    rng = max(prior) - min(prior)
    jump = abs(closes[-1] - closes[-2])
    return {
        "thin": False,
        "n": len(closes),
        "pinned": rng < 0.005 and jump > 0.02,
        "range10_bp": (max(closes) - min(closes)) * 100,
    }


def fetch_quote(symbol, want_series=False):
    rng = "1mo" if want_series else "5d"
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/"
           "{}?range={}&interval=1d".format(urllib.parse.quote(symbol), rng))
    res = json.loads(_get(url))["chart"]["result"]
    if not res:
        raise RuntimeError("no result")
    r = res[0]
    m = r["meta"]
    last = m.get("regularMarketPrice")
    prev = m.get("chartPreviousClose") or m.get("previousClose")
    ts = m.get("regularMarketTime")
    out = {
        "last": last,
        "prev": prev,
        "chg": (last - prev) if (last is not None and prev is not None) else None,
        "time": (datetime.fromtimestamp(ts, timezone.utc).isoformat() if ts else None),
    }
    if want_series:
        stamps = r.get("timestamp") or []
        quote = (r.get("indicators", {}).get("quote") or [{}])[0]
        closes = quote.get("close") or []
        ser = [(datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d"), c)
               for t, c in zip(stamps, closes) if c is not None]
        out["series"] = ser
        out.update(_roll_check(ser))
        if ser:
            # Quote meta (regularMarketPrice) untuk simbol continuous "=F" kadang
            # mengutip kontrak yang BERBEDA dari deret bar hariannya. Close tersettle
            # konsisten dengan deret, jadi itu yang dijadikan acuan untuk implied rate.
            out["settled"] = ser[-1][1]
            out["settled_date"] = ser[-1][0]
            if last is not None:
                out["meta_gap_bp"] = abs(last - ser[-1][1]) * 100
    return out


# ---------------------------------------------------------------- peluang kebijakan

HIKE_STEP = 0.25


def hike_probability(impl_zq, effr, quote):
    """Ubah implied rate ZQ jadi peluang kenaikan bunga 25 bp pada pertemuan berikutnya.

    Rumusnya sepele — (implied - EFFR) / 0,25 — tapi angkanya hanya sahih kalau
    kontraknya masih punya isi forward. Tiga hal bisa merusaknya:

      1. ZQ settle ke RATA-RATA EFFR bulan kontraknya. Kalau Yahoo masih
         memegang kontrak bulan BERJALAN, sebagian bulan sudah terealisasi dan
         peluangnya bias ke bawah secara sistematis.
      2. Menjelang expiry harganya "pinned" ke realized: datar berhari-hari lalu
         melompat saat roll. _roll_check() menandai ini.
      3. Setelah konvergen penuh, implied == EFFR persis dan rumusnya
         mengembalikan 0% — bukan karena pasar menghargakan nol kenaikan.

    KEJADIAN NYATA 29-30 Agustus 2026: impl_ZQ terbaca 3,630 dengan EFFR 3,630,
    menghasilkan peluang 0%, padahal CME FedWatch saat itu ~64%. Nilai itu
    sempat masuk ekspor tanpa peringatan apa pun. Guard di bawah ada untuk itu.

    Mengembalikan (peluang_persen, sahih, catatan). Peluang tetap dihitung saat
    tidak sahih supaya bisa diperiksa, tapi `sahih=False` menandai jangan dipakai.
    """
    if impl_zq is None or effr is None:
        return None, False, "impl_ZQ atau EFFR tidak tersedia"
    spread = impl_zq - float(effr)
    prob = round(100.0 * spread / HIKE_STEP, 1)
    if quote.get("pinned"):
        return prob, False, "kontrak pinned menjelang roll — implied tidak forward-looking"
    if quote.get("thin"):
        return prob, False, "riwayat kontrak terlalu pendek (%s sesi)" % quote.get("n", 0)
    if abs(spread) < 0.01:
        return prob, False, "implied == EFFR (<1 bp) — kontrak sudah konvergen ke realized"
    if not (-25.0 <= prob <= 125.0):
        return prob, False, "peluang di luar rentang wajar — periksa kontrak/EFFR"
    return prob, True, ""


# ---------------------------------------------------------------- snapshot

def flatten(snap):
    row = {"run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    par, real = snap.get("par"), snap.get("real")
    if par:
        row["curve_date"] = par[0]
        for t, v in par[1].items():
            row["nom_" + t] = v
    if real:
        for t, v in real[1].items():
            row["real_" + t] = v
        if par:
            for t in BE_TENORS:
                if t in par[1] and t in real[1]:
                    row["be_" + t] = round(par[1][t] - real[1][t], 4)
    for sym, _l, is_rate in FUTURES:
        q = (snap.get("futures") or {}).get(sym)
        if q and q.get("last") is not None:
            key = sym.replace("=F", "")
            base = q.get("settled", q["last"])   # settle untuk SEMUA futures
            row["fut_" + key] = base
            if is_rate:
                row["impl_" + key] = round(100.0 - base, 4)
                row["fut_%s_live" % key] = q["last"]
                if q.get("settled_date"):
                    row["fut_%s_asof" % key] = q["settled_date"]
    for t, r in (snap.get("nyfed") or {}).items():
        row[t.lower()] = r["rate"]
    # Peluang kenaikan bunga — angka keputusan, bukan level mentah.
    # HANYA dari ZQ. SR3 adalah SOFR 3 BULAN: ia mencakup lebih dari satu
    # pertemuan FOMC, jadi (implied - EFFR)/0,25 di SR3 menghasilkan angka
    # seperti 101-103% yang tidak punya arti sebagai probabilitas. Jangan
    # ditambahkan di sini.
    zq = (snap.get("futures") or {}).get("ZQ=F") or {}
    prob, ok, note = hike_probability(row.get("impl_ZQ"), row.get("effr"), zq)
    if prob is not None:
        row["hike_prob"] = prob
        row["hike_prob_ok"] = int(bool(ok))
        if note:
            row["hike_prob_note"] = note
    for sym, _l in ETFS:
        q = (snap.get("etf") or {}).get(sym)
        if q and q.get("last") is not None:
            row["etf_" + sym] = q["last"]
    return row


# ---------------------------------------------------------------- main

def collect():
    snap, errors = {}, {}
    syms = [s for s, _l, _r in FUTURES] + [s for s, _l in ETFS]

    with ThreadPoolExecutor(max_workers=12) as ex:
        f_par = ex.submit(_safe, fetch_curve, "daily_treasury_yield_curve", PAR_FIELDS)
        f_real = ex.submit(_safe, fetch_curve, "daily_treasury_real_yield_curve", REAL_FIELDS)
        f_ny = ex.submit(_safe, fetch_nyfed)
        f_q = {s: ex.submit(_safe, fetch_quote, s, s.endswith("=F")) for s in syms}

        par, err = f_par.result()
        if err:
            errors["treasury_par"] = err
        else:
            snap["par"], snap["par_prev"] = par

        real, err = f_real.result()
        if err:
            errors["treasury_real"] = err
        else:
            snap["real"], snap["real_prev"] = real

        ny, err = f_ny.result()
        if err:
            errors["nyfed"] = err
        else:
            snap["nyfed"] = ny

        snap["futures"], snap["etf"] = {}, {}
        for s, fut in f_q.items():
            q, err = fut.result()
            if err:
                errors[s] = err
                continue
            (snap["futures"] if s.endswith("=F") else snap["etf"])[s] = q

    return snap, errors


def main():
    snap, errors = collect()
    if not snap.get("par") and not snap.get("futures"):
        print(json.dumps({"errors": errors}), file=sys.stderr)
        return 1
    print(json.dumps({"snapshot": flatten(snap), "errors": errors}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
