#!/usr/bin/env python3
"""Rilis BLS (Bureau of Labor Statistics) -> site/data/bls.json.

www.bls.gov menolak semua pengambilan otomatis (HTTP 403 untuk jadwal, PDF, RSS, robots.txt;
dicek 13 Des 2026). Blokir itu TIDAK ditembus. Sumbernya jalur yang memang disediakan:

  angka      BLS Public Data API (api.bls.gov). v1 tanpa kunci; kalau secret BLS_API_KEY ada, v2.
  tanggal    kalender rilis FRED (fred.stlouisfed.org/releases/calendar?rid=N&y=YYYY): semua tanggal
             rilis setahun, yang sudah lewat dan yang akan datang. Real Earnings ikut tanggal CPI.
             Ditambah jadwal_bls.json: jadwal resmi BLS (dengan periode data) yang disalin manual dari
             bls.gov/schedule/news_release/, karena FRED belum memuat tahun depan. Perbarui berkas itu
             tiap BLS menerbitkan jadwal tahun baru (biasanya akhir tahun).
  PDF        tautan saja, dibuka di browser pengguna: rilis terbaru = news.release/pdf/<kode>.pdf,
             rilis lama = news.release/archives/<kode>_MMDDYYYY.pdf (pola dicek di halaman arsip BLS).

Tiap rilis punya kategori (harga, tenaga kerja, daerah, upah, produktivitas), daftar "sudah rilis"
(13 terakhir, dengan PDF) dan "akan rilis", plus angka utama dari seri resminya. Stdlib saja.
"""

import json
import os
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "site", "data", "bls.json")
JADWAL = os.path.join(HERE, "jadwal_bls.json")
ET, WIB = ZoneInfo("America/New_York"), ZoneInfo("Asia/Jakarta")
BULAN = {m: i for i, m in enumerate(["", "January", "February", "March", "April", "May", "June", "July",
                                      "August", "September", "October", "November", "December"]) if m}
NAMA_BLN = ["", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]

KATEGORI = ["Harga & inflasi", "Tenaga kerja", "Tenaga kerja daerah", "Upah & kompensasi", "Produktivitas"]

# kode = nama berkas PDF BLS; arsip = halaman arsip (bls.gov/bls/news-release/<arsip>.htm);
# rid = id rilis di FRED (atau ikut = pakai tanggal rid lain); angka = (seri, label, cara hitung).
#   mm = % perubahan dari periode sebelumnya (seri SA), yy = % dari periode sama tahun lalu,
#   chg = selisih level (ribu), nilai = angka apa adanya.
RILIS = [
    {"kode": "cpi", "nama": "Consumer Price Index (CPI)", "kategori": "Harga & inflasi", "rid": 10, "jam": "08:30",
     "angka": [("CUSR0000SA0", "CPI m/m", "mm"), ("CUUR0000SA0", "CPI y/y", "yy"),
               ("CUSR0000SA0L1E", "CPI inti m/m", "mm"), ("CUUR0000SA0L1E", "CPI inti y/y", "yy")]},
    {"kode": "ppi", "nama": "Producer Price Index (PPI)", "kategori": "Harga & inflasi", "rid": 46, "jam": "08:30",
     "angka": [("WPSFD4", "PPI final demand m/m", "mm"), ("WPUFD4", "PPI final demand y/y", "yy"),
               ("WPUFD49104", "PPI ex pangan & energi y/y", "yy")]},
    {"kode": "ximpim", "nama": "Import/Export Price Indexes", "kategori": "Harga & inflasi", "rid": 188, "jam": "08:30",
     "angka": [("EIUIR", "Harga impor m/m", "mm"), ("EIUIR", "Harga impor y/y", "yy"),
               ("EIUIQ", "Harga ekspor m/m", "mm"), ("EIUIQ", "Harga ekspor y/y", "yy")]},
    {"kode": "empsit", "nama": "Employment Situation (NFP)", "kategori": "Tenaga kerja", "rid": 50, "jam": "08:30",
     "angka": [("CES0000000001", "Payroll nonfarm, perubahan (ribu)", "chg"), ("LNS14000000", "Tingkat pengangguran %", "nilai"),
               ("CES0500000003", "Upah per jam m/m", "mm"), ("CES0500000003", "Upah per jam y/y", "yy"),
               ("LNS11300000", "Partisipasi angkatan kerja %", "nilai")]},
    {"kode": "jolts", "nama": "Job Openings and Labor Turnover (JOLTS)", "kategori": "Tenaga kerja", "rid": 192, "jam": "10:00",
     "angka": [("JTS000000000000000JOL", "Lowongan kerja (ribu)", "nilai"), ("JTS000000000000000QUR", "Quits rate %", "nilai")]},
    {"kode": "laus", "nama": "State Employment and Unemployment", "kategori": "Tenaga kerja daerah", "rid": 112, "jam": "10:00", "angka": []},
    {"kode": "metro", "nama": "Metropolitan Area Employment and Unemployment", "kategori": "Tenaga kerja daerah", "rid": 113, "jam": "10:00", "angka": []},
    {"kode": "cewqtr", "nama": "County Employment and Wages (QCEW)", "kategori": "Tenaga kerja daerah", "rid": 362, "jam": "10:00", "angka": []},
    {"kode": "eci", "nama": "Employment Cost Index (ECI)", "kategori": "Upah & kompensasi", "rid": 11, "jam": "08:30",
     "angka": [("CIS1010000000000Q", "ECI kuartalan %", "nilai"), ("CIU1010000000000A", "ECI 12 bulan %", "nilai")]},
    {"kode": "realer", "nama": "Real Earnings", "kategori": "Upah & kompensasi", "ikut": 10, "jam": "08:30",
     "angka": [("CES0500000013", "Upah riil per jam m/m", "mm"), ("CES0500000013", "Upah riil per jam y/y", "yy")]},
    {"kode": "wkyeng", "nama": "Usual Weekly Earnings", "kategori": "Upah & kompensasi", "rid": 332, "jam": "10:00",
     "angka": [("LEU0252881500", "Median upah mingguan (USD)", "nilai"), ("LEU0252881500", "Median upah mingguan y/y", "yy")]},
    {"kode": "prod2", "arsip": "prod", "nama": "Productivity and Costs", "kategori": "Produktivitas", "rid": 47, "jam": "08:30",
     "angka": [("PRS85006092", "Produktivitas nonfarm, q/q tahunan %", "nilai"),
               ("PRS85006112", "Biaya tenaga kerja per unit, q/q tahunan %", "nilai")]},
]
SUDAH_MAKS, AKAN_MAKS = 13, 6


def iso(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def kalender_fred(tahun):
    """({rid: set(tanggal)}, errors) untuk semua rid di RILIS. UA bawaan Python: CDN FRED men-timeout UA browser."""
    rid = sorted({r["rid"] for r in RILIS if "rid" in r})
    tugas = [(i, y) for i in rid for y in tahun]

    def ambil(t):
        try:
            with urllib.request.urlopen("https://fred.stlouisfed.org/releases/calendar?rid=%d&y=%d" % t, timeout=45) as r:
                return t, r.read().decode("utf-8", "replace"), None
        except Exception as e:  # noqa: BLE001
            return t, "", "FRED kalender rid=%d %d: %s" % (t + (e,))

    with ThreadPoolExecutor(4) as ex:
        hasil = list(ex.map(ambil, tugas))
    tanggal, errors = {}, []
    for (i, _y), html, err in hasil:
        if err:
            errors.append(err)
        for mon, day, yr in re.findall(r"font-weight: bold;\">[A-Za-z]+ ([A-Za-z]+) (\d{1,2}), (\d{4})<", html):
            try:
                tanggal.setdefault(i, set()).add(date(int(yr), BULAN[mon], int(day)))
            except (KeyError, ValueError):
                pass
    return tanggal, errors


def ambil_bls(seri, tahun0, tahun1):
    kunci = os.environ.get("BLS_API_KEY", "").strip()
    payload = {"seriesid": seri, "startyear": str(tahun0), "endyear": str(tahun1)}
    url = "https://api.bls.gov/publicAPI/v1/timeseries/data/"
    if kunci:
        url, payload["registrationkey"] = "https://api.bls.gov/publicAPI/v2/timeseries/data/", kunci
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as r:
        d = json.loads(r.read().decode("utf-8", "replace"))
    if d.get("status") != "REQUEST_SUCCEEDED":
        raise RuntimeError("BLS API: %s %s" % (d.get("status"), d.get("message")))
    out = {}
    for s in d["Results"]["series"]:
        obs = []
        for x in s["data"]:
            p = x["period"]
            if not re.match(r"^[MQ]\d\d$", p) or p == "M13":
                continue
            try:
                obs.append((int(x["year"]), p, float(x["value"])))
            except ValueError:
                pass
        obs.sort(reverse=True)  # terbaru dulu
        out[s["seriesID"]] = obs
    return out


def label_periode(y, p):
    return ("%s %d" % (NAMA_BLN[int(p[1:])], y)) if p[0] == "M" else ("Q%d %d" % (int(p[1:]), y))


def hitung(obs, cara, i=0):
    """Nilai untuk observasi ke-i (0 = terbaru) sesuai cara hitung; None kalau tidak cukup data."""
    if len(obs) <= i:
        return None
    y, p, v = obs[i]
    if cara == "nilai":
        return v
    if cara in ("mm", "chg"):
        if len(obs) <= i + 1:
            return None
        v1 = obs[i + 1][2]
        return v - v1 if cara == "chg" else (v / v1 - 1) * 100
    if cara == "yy":
        lalu = next((o[2] for o in obs if o[0] == y - 1 and o[1] == p), None)
        return None if lalu is None else (v / lalu - 1) * 100
    return None


def main():
    sekarang = datetime.now(timezone.utc)
    hari_ini = sekarang.astimezone(ET).date()
    s_iso = iso(sekarang)
    lama = {}
    if os.path.exists(OUT):
        try:
            lama = {r["kode"]: r for r in json.load(open(OUT, encoding="utf8")).get("rilis", [])}
        except (ValueError, KeyError):
            lama = {}

    errors = []
    tanggal, e = kalender_fred([hari_ini.year - 1, hari_ini.year, hari_ini.year + 1])
    errors += e
    seri = sorted({s for r in RILIS for s, _, _ in r["angka"]})
    try:
        data = ambil_bls(seri, hari_ini.year - 2, hari_ini.year)
        print("  BLS API: %d seri" % len(data))
    except Exception as ex:  # noqa: BLE001
        data = None
        errors.append("BLS API: %s" % ex)
        print("  ! BLS API: %s" % ex, file=sys.stderr)

    try:
        jadwal = json.load(open(JADWAL, encoding="utf8"))["rilis"]
    except (OSError, ValueError, KeyError) as ex:
        jadwal = {}
        errors.append("jadwal_bls.json: %s" % ex)

    rilis = []
    for r in RILIS:
        kode, arsip = r["kode"], r.get("arsip", r["kode"])
        jam_h, jam_m = map(int, r["jam"].split(":"))
        resmi = {x["tanggal"]: x for x in jadwal.get(kode, [])}
        tgl = set(tanggal.get(r.get("rid", r.get("ikut")), set())) | {date.fromisoformat(k) for k in resmi}
        if not tgl and kode in lama:  # semua sumber gagal: pakai jadwal run lalu
            tgl = {date.fromisoformat(x["tanggal"]) for x in lama[kode].get("sudah", []) + lama[kode].get("akan", [])}
            errors.append("tanggal %s dari run sebelumnya" % kode)
        sudah, akan = [], []
        for d in sorted(tgl):
            j = resmi.get(d.isoformat(), {})
            hh, mm = map(int, j["jam_et"].split(":")) if j.get("jam_et") else (jam_h, jam_m)
            t = datetime(d.year, d.month, d.day, hh, mm, tzinfo=ET)
            x = {"tanggal": d.isoformat(), "utc": iso(t), "wib": t.astimezone(WIB).strftime("%Y-%m-%d %H:%M"),
                 "periode": j.get("periode")}
            if t <= sekarang:
                x["pdf"] = "https://www.bls.gov/news.release/archives/%s_%s.pdf" % (kode, d.strftime("%m%d%Y"))
                sudah.append(x)
            else:
                akan.append(x)
        sudah = sudah[::-1][:SUDAH_MAKS]  # terbaru dulu
        akan = akan[:AKAN_MAKS]

        angka = []
        if data is not None:
            for sid, label, cara in r["angka"]:
                obs = data.get(sid, [])
                v = hitung(obs, cara)
                if v is None:
                    continue
                angka.append({"seri": sid, "label": label, "cara": cara, "nilai": round(v, 3),
                              "sebelum": None if hitung(obs, cara, 1) is None else round(hitung(obs, cara, 1), 3),
                              "periode": label_periode(obs[0][0], obs[0][1])})
        elif kode in lama:
            angka = lama[kode].get("angka", [])

        rilis.append({
            "kode": kode, "nama": r["nama"], "kategori": r["kategori"], "jam_et": r["jam"],
            "sudah": sudah, "akan": akan, "angka": angka,
            "pdf_terbaru": "https://www.bls.gov/news.release/pdf/%s.pdf" % kode,
            "html_terbaru": "https://www.bls.gov/news.release/%s.nr0.htm" % kode,
            "arsip": "https://www.bls.gov/bls/news-release/%s.htm" % arsip,
        })
        print("  %-7s: %d sudah, %d akan, %d angka" % (kode, len(sudah), len(akan), len(angka)))

    d = {
        "nama": "BLS",
        "dibuat_utc": s_iso,
        "sumber": "BLS Public Data API (angka) + kalender rilis FRED dan jadwal resmi BLS (tanggal); PDF ditautkan ke bls.gov",
        "jadwal_disalin": json.load(open(JADWAL, encoding="utf8")).get("disalin") if os.path.exists(JADWAL) else None,
        "catatan": "www.bls.gov menolak pengambilan otomatis, jadi PDF tidak diunduh pipeline: tombol PDF membuka "
                   "berkas resmi di bls.gov dari browser. Jam rilis ET dikonversi ke WIB.",
        "kategori": KATEGORI,
        "rilis": rilis,
        "errors": errors,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    print("bls.json: %d rilis, %d error" % (len(rilis), len(errors)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
