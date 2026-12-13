#!/usr/bin/env python3
"""Jalankan econ.py + calendar_us.py, lalu ringkas jadi site/data/econ.json.

Sumber: BLS API v1, Fed (H.15, RSS), Yahoo (DXY), FRED (kalau FRED_API_KEY ada,
di cloud lewat GitHub Secrets). Folder data/ disimpan di Actions cache supaya
_state.json (deteksi rilis baru), releases.log, dan cadangan fred.csv bertahan.
Stdlib saja.
"""

import csv
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ECON = os.path.join(HERE, "data", "econ")
KAL = os.path.join(HERE, "data", "calendar_us.csv")
OUT = os.path.join(ROOT, "site", "data", "econ.json")
ET, WIB = ZoneInfo("America/New_York"), ZoneInfo("Asia/Jakarta")

# Seri FRED harian/mingguan yang ditampilkan sebagai tabel indikator (urutan tampil).
INDIKATOR = ["T10YIE", "T5YIE", "T5YIFR", "EXPINF10YR", "MICH", "T10Y2Y", "T10Y3M",
             "BAMLH0A0HYM2", "NFCI", "RRPONTSYD", "WALCL", "ICSA", "DTWEXBGS"]
SATUAN = {"RRPONTSYD": "miliar $", "WALCL": "juta $", "ICSA": "orang", "NFCI": "indeks",
          "DTWEXBGS": "indeks"}


def jalan(skrip, *arg):
    """Jalankan skrip; kembalikan daftar error dari baris stderr '  ! ...'."""
    p = subprocess.run([sys.executable, os.path.join(HERE, skrip), *arg],
                       capture_output=True, text=True, timeout=600)
    sys.stdout.write(p.stdout[-3000:])
    err = [l.strip()[2:] for l in p.stderr.splitlines() if l.strip().startswith("! ")]
    if p.returncode != 0:
        err.append("%s keluar dengan kode %d" % (skrip, p.returncode))
    return err


def baca(nama):
    path = os.path.join(ECON, nama)
    if not os.path.exists(path):
        return []
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def angka(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def per_seri(rows, kunci_waktu):
    out = defaultdict(list)
    for r in rows:
        v = angka(r.get("value"))
        if v is not None:
            out[r["series_id"]].append((r[kunci_waktu][:7] if kunci_waktu == "period" else r[kunci_waktu], v))
    for s in out.values():
        s.sort()
    return out


def yoy(seri, i):
    """Perubahan 12 bulan (%) untuk titik ke-i; None kalau bulan pembandingnya tidak ada."""
    per, v = seri[i]
    lalu = "%04d-%s" % (int(per[:4]) - 1, per[5:7])
    d = dict((p[:7], x) for p, x in seri)
    return round(100.0 * (v / d[lalu] - 1), 2) if lalu in d else None


def mom(seri):
    if len(seri) < 2:
        return None
    (p1, v1), (p0, v0) = seri[-1], seri[-2]
    y1, m1, y0, m0 = int(p1[:4]), int(p1[5:7]), int(p0[:4]), int(p0[5:7])
    if (y1 * 12 + m1) - (y0 * 12 + m0) != 1:   # bulan bolong (mis. shutdown) -> tidak dihitung
        return None
    return round(100.0 * (v1 / v0 - 1), 2)


def baris_harga(nama, sumber, nsa, sa=None):
    """Satu baris tabel inflasi: YoY dari seri NSA, MoM dari seri SA (kalau ada)."""
    if not nsa:
        return None
    return {"nama": nama, "sumber": sumber, "periode": nsa[-1][0][:7],
            "yoy": yoy(nsa, len(nsa) - 1),
            "yoy_sebelum": yoy(nsa, len(nsa) - 2) if len(nsa) > 1 else None,
            "mom": mom(sa if sa else nsa)}


def persentil(xs, v):
    xs = [x for x in xs if x is not None]
    return round(100.0 * sum(1 for x in xs if x <= v) / len(xs)) if xs and v is not None else None


def ke_wib(tgl, jam_et):
    if not jam_et or ":" not in jam_et:
        return None
    h, m = map(int, jam_et.split(":"))
    y, mo, d = map(int, tgl.split("-"))
    w = datetime(y, mo, d, h, m, tzinfo=ET).astimezone(WIB)
    return w.strftime("%Y-%m-%d %H:%M")


def main():
    errors = jalan("econ.py") + jalan("calendar_us.py", "--weeks", "8")
    kunci = os.environ.get("FRED_API_KEY", "").strip()
    fred_aktif = bool(kunci)
    if kunci:  # econ.json masuk repo publik: kunci tidak boleh ikut walau terselip di pesan error
        errors = [e.replace(kunci, "***") for e in errors]
    else:      # tanpa kunci: seri FRED dari CSV publik (tanggal rilis pasti tetap butuh kunci)
        errors += jalan("fred_csv.py")
    fred_sumber = "api" if kunci else "csv"

    bls = per_seri(baca("bls.csv"), "period")
    fred_rows = baca("fred.csv")
    fred = per_seri(fred_rows, "date")
    nama_fred = {r["series_id"]: (r["series_name"], r["dimension"]) for r in fred_rows}

    inflasi = [b for b in [
        baris_harga("CPI", "BLS", bls.get("CUUR0000SA0"), bls.get("CUSR0000SA0")),
        baris_harga("CPI inti", "BLS", bls.get("CUUR0000SA0L1E"), bls.get("CUSR0000SA0L1E")),
        baris_harga("PCE", "BEA via FRED", fred.get("PCEPI")),
        baris_harga("PCE inti", "BEA via FRED", fred.get("PCEPILFE")),
        baris_harga("PPI final demand", "BLS", bls.get("WPUFD4")),
        baris_harga("PPI inti", "BLS", bls.get("WPUFD49104")),
    ] if b]

    kerja = []
    u = bls.get("LNS14000000")
    if u:
        kerja.append({"nama": "Tingkat pengangguran", "periode": u[-1][0], "nilai": u[-1][1], "satuan": "%",
                      "ubah": round(u[-1][1] - u[-2][1], 2) if mom(u) is not None else None, "ubah_satuan": "poin"})
    nfp = bls.get("CES0000000001")
    if nfp:
        kerja.append({"nama": "Nonfarm payrolls (perubahan)", "periode": nfp[-1][0],
                      "nilai": round(nfp[-1][1] - nfp[-2][1]) if mom(nfp) is not None else None,
                      "satuan": "ribu", "ubah": None, "ubah_satuan": ""})
    ahe = bls.get("CES0500000003")
    if ahe:
        kerja.append({"nama": "Upah per jam (YoY)", "periode": ahe[-1][0], "nilai": yoy(ahe, len(ahe) - 1),
                      "satuan": "%", "ubah": mom(ahe), "ubah_satuan": "% m/m"})

    indikator = []
    for sid in INDIKATOR:
        s = fred.get(sid)
        if not s:
            continue
        nm, dim = nama_fred.get(sid, (sid, ""))
        indikator.append({"sid": sid, "nama": nm, "dimensi": dim, "tanggal": s[-1][0], "nilai": s[-1][1],
                          "ubah": round(s[-1][1] - s[-2][1], 4) if len(s) > 1 else None,
                          "satuan": SATUAN.get(sid, "%"), "persentil": persentil([x for _d, x in s], s[-1][1]),
                          "n": len(s)})

    dxy = baca("dxy.csv")
    dxy_info = {"tanggal": dxy[-1]["date"], "nilai": angka(dxy[-1]["close"]),
                "ubah_20h": round(angka(dxy[-1]["close"]) - angka(dxy[0]["close"]), 3)} if dxy else None

    hari_ini = date.today().isoformat()
    batas = (date.today() + timedelta(days=21)).isoformat()

    # Baris perkiraan (○/◐) untuk rilis bulan M memuat data bulan M-1. Kalau data M-1
    # itu SUDAH ada di BLS, rilisnya sudah lewat dan tebakan tanggalnya salah — buang.
    # (Contoh 13 Des 2026: CPI Nov sudah terbit, tapi aturan "~tgl 12" menaruh CPI di 14 Des.)
    bukti = {"CPI": "CUUR0000SA0", "PPI": "WPUFD4", "Employment Situation (NFP)": "CES0000000001"}

    def sudah_terbit(r):
        sid = bukti.get(r["event"])
        if r["certainty"] == "exact" or not sid or not bls.get(sid):
            return False
        y, m = int(r["date"][:4]), int(r["date"][5:7])
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
        return bls[sid][-1][0] >= "%04d-%02d" % (y, m)

    kalender, dibuang = [], []
    if os.path.exists(KAL):
        with open(KAL, newline="") as f:
            for r in csv.DictReader(f):
                if hari_ini <= r["date"] <= batas and sudah_terbit(r):
                    dibuang.append("%s %s" % (r["event"], r["date"]))
                elif hari_ini <= r["date"] <= batas:
                    k = {"tanggal": r["date"], "jam_et": r["time_et"], "wib": ke_wib(r["date"], r["time_et"]),
                         "acara": r["event"], "sumber": r["source"], "kepastian": r["certainty"]}
                    # Aturan "Jumat pertama / hari kerja ke-N" tidak tahu hari libur federal.
                    if r["certainty"] == "computed" and r["date"][5:] in ("01-01", "07-04", "12-25"):
                        k["kepastian"] = "estimated"
                        k["catatan"] = "jatuh di hari libur AS — tanggal sebenarnya bergeser"
                    kalender.append(k)

    berita = []
    for r in baca("fed_news.csv"):
        try:
            t = parsedate_to_datetime(r["pub_date"]).astimezone(timezone.utc)
        except (TypeError, ValueError):
            continue
        berita.append({"utc": t.strftime("%Y-%m-%dT%H:%M:%SZ"), "judul": r["title"], "link": r["link"],
                       "jenis": "pidato" if r["feed"] == "speeches" else "pers"})
    lihat, unik = set(), []
    for b in sorted(berita, key=lambda b: b["utc"], reverse=True):
        if b["link"] not in lihat:
            lihat.add(b["link"]); unik.append(b)

    rilis = []
    log = os.path.join(ECON, "releases.log")
    if os.path.exists(log):
        dua_minggu = (datetime.now(timezone.utc) - timedelta(days=14)).strftime("%Y-%m-%dT%H:%M")
        for l in open(log, encoding="utf-8", errors="replace"):
            m = re.match(r"(\S+)\s+(RILIS BARU|DATA LAMA|DATA HILANG|H\.15 terbaru)(.*)", l.rstrip())
            if m and m.group(1) >= dua_minggu and not m.group(2).startswith("H.15"):
                rilis.append({"utc": m.group(1)[:16] + "Z", "teks": (m.group(2) + m.group(3)).strip()})

    core_pce = fred.get("PCEPILFE") or []
    core_cpi = bls.get("CUUR0000SA0L1E") or []
    fwd = fred.get("T5YIFR") or []
    out = {
        "nama": "Data ekonomi",
        "dibuat_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sumber": "BLS API · BEA/Fed via FRED · federalreserve.gov (RSS, kalender FOMC) · Yahoo (DXY)",
        "catatan": "YoY dari seri NSA, m/m dari seri SA. Kalender: ● pasti (sumber resmi), ◐ dihitung dari "
                   "aturan kalender, ○ perkiraan pola — cek ulang ○ sebelum dipakai.",
        "fred_aktif": fred_aktif,
        "fred_sumber": fred_sumber,
        "inflasi": inflasi,
        "kerja": kerja,
        "indikator": indikator,
        "dxy": dxy_info,
        "kalender": kalender,
        "kalender_dibuang": dibuang,
        "berita": unik[:8],
        "rilis_baru": rilis[-12:][::-1],
        "seri": {
            "core_pce_yoy": {"tanggal": [p for p, _v in core_pce[12:]],
                             "nilai": [yoy(core_pce, i) for i in range(12, len(core_pce))]},
            "core_cpi_yoy": {"tanggal": [p + "-01" for p, _v in core_cpi[12:]],
                             "nilai": [yoy(core_cpi, i) for i in range(12, len(core_cpi))]},
            "fwd_5y5y": {"tanggal": [d for d, _v in fwd], "nilai": [v for _d, v in fwd]},
        },
        "errors": errors,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".tmp"
    with open(tmp, "w") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, OUT)
    print("ringkas: %s · %d B · FRED %s · kalender %d · error: %s" % (
        OUT, os.path.getsize(OUT), "aktif" if fred_aktif else "TIDAK aktif", len(kalender),
        "; ".join(errors) or "-"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
