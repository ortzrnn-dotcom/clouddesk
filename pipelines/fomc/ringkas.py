#!/usr/bin/env python3
"""Jalankan tarik_fomc.py, lalu ringkas jadi site/data/fomc.json.

Isi: rapat tahun ini, rapat berikut, keputusan terakhir, selisih pernyataan terhadap
rapat sebelumnya (otomatis, per kata), SEP terbaru vs edisi sebelumnya, dot plot,
dan rilis pers kebijakan moneter. Folder raw/ teks/ data/ disimpan di Actions cache
supaya dokumen lama tidak diunduh ulang. Stdlib saja (PyMuPDF opsional).
"""

import csv
import difflib
import json
import os
import re
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "site", "data", "fomc.json")
ET, WIB = ZoneInfo("America/New_York"), ZoneInfo("Asia/Jakarta")
BULAN = ["January", "February", "March", "April", "May", "June", "July", "August",
         "September", "October", "November", "December"]
VAR = [("Federal funds rate", "Suku bunga Fed (akhir tahun)"), ("PCE inflation", "Inflasi PCE"),
       ("Core PCE inflation", "Inflasi PCE inti"), ("Unemployment rate", "Pengangguran"),
       ("Change in real GDP", "Pertumbuhan PDB riil")]

sys.path.insert(0, HERE)


def tarik(tahun):
    p = subprocess.run([sys.executable, os.path.join(HERE, "tarik_fomc.py"), str(tahun)],
                       capture_output=True, text=True, timeout=900, cwd=HERE)
    sys.stdout.write(p.stdout[-2000:])
    if p.returncode != 0:
        akhir = (p.stderr.strip().splitlines() or ["?"])[-1]
        return ["tarik_fomc.py %d gagal: %s" % (tahun, akhir[:200])]
    return []


def baca(nama):
    path = os.path.join(HERE, "data", nama)
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf8") as f:
        return list(csv.DictReader(f))


def teks(d, jenis):
    path = os.path.join(HERE, "teks", d[:4], "%s_%s.txt" % (d, jenis))
    return open(path, encoding="utf8").read() if os.path.exists(path) else ""


def angka(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def wib_14et(d):
    """Keputusan dan notulen FOMC terbit 14.00 ET."""
    return datetime(d.year, d.month, d.day, 14, 0, tzinfo=ET).astimezone(WIB).strftime("%Y-%m-%d %H:%M")


def tanggal_rapat(bulan, hari, tahun):
    """'27-28' / '8-9*' / '30-1' (lintas bulan) -> tanggal hari terakhir (hari keputusan)."""
    ns = [int(x) for x in re.findall(r"\d+", hari)]
    if not ns:
        return None
    m = BULAN.index(bulan) + 1
    if len(ns) > 1 and ns[-1] < ns[0]:
        m += 1
    return date(tahun + (m > 12), (m - 1) % 12 + 1, ns[-1])


# ------------------------------------------------------------ selisih pernyataan

def norm(t):
    t = re.sub(r"[^\S\n]", " ", t)  # NBSP/U+202F/thin space -> spasi biasa (pola ASCII saja)
    return t.replace("’", "'").replace("“", '"').replace("”", '"')


def kalimat(t):
    out = []
    for p in norm(t).split("\n"):
        out += [s for s in re.split(r"(?<=[.:;?!])\s+", p.strip()) if s]
    return out


def diff_kata(a, b):
    A, B, tok = a.split(), b.split(), []
    for op, i, j, k, l in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if op == "equal":
            tok.append(["=", " ".join(A[i:j])])
        else:
            if i < j:
                tok.append(["-", " ".join(A[i:j])])
            if k < l:
                tok.append(["+", " ".join(B[k:l])])
    return tok


def diff_pernyataan(lama, baru):
    """Blok: {"sama": n} untuk n kalimat identik, atau {"token": [[op, teks], ...]}."""
    A, B = kalimat(lama), kalimat(baru)
    blok, tambah, hapus = [], 0, 0
    for op, i, j, k, l in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if op == "equal":
            blok.append({"sama": j - i})
            continue
        x, y = " ".join(A[i:j]), " ".join(B[k:l])
        if x and y and difflib.SequenceMatcher(None, x.split(), y.split(), autojunk=False).ratio() > 0.4:
            tok = diff_kata(x, y)
        else:
            tok = ([["-", x]] if x else []) + ([["+", y]] if y else [])
        hapus += sum(len(t.split()) for o, t in tok if o == "-")
        tambah += sum(len(t.split()) for o, t in tok if o == "+")
        blok.append({"token": tok})
    return {"blok": blok, "kata_tambah": tambah, "kata_hapus": hapus,
            "kalimat_sama": sum(b.get("sama", 0) for b in blok), "kalimat_baru": len(B)}


# ------------------------------------------------------------ SEP + dot

def ringkas_sep(sep_rows, d):
    rows = [r for r in sep_rows if r["rapat_sep"] == d]
    if not rows:
        return None
    edisi_lama = next((r["edisi"] for r in rows if r["edisi"] != "terbaru"), "")
    horizon = list(dict.fromkeys(r["horizon"] for r in rows if r["edisi"] == "terbaru"))
    tabel = []
    for v, nama in VAR:
        sel = {}
        for h in horizon:
            baru = next((angka(r["median"]) for r in rows if r["variabel"] == v and r["horizon"] == h and r["edisi"] == "terbaru"), None)
            lama = next((angka(r["median"]) for r in rows if r["variabel"] == v and r["horizon"] == h and r["edisi"] != "terbaru"), None)
            sel[h] = {"median": baru, "sebelum": lama}
        tabel.append({"variabel": v, "nama": nama, "nilai": sel})
    return {"rapat": d, "horizon": horizon, "edisi_sebelum": edisi_lama, "tabel": tabel}


def ringkas_dot(dot_rows, d):
    rows = [r for r in dot_rows if r["rapat_sep"] == d]
    out = []
    for h in sorted(dict.fromkeys(r["horizon"] for r in rows), key=lambda h: (not h[:4].isdigit(), h)):
        lv = sorted(((float(r["level"]), int(r["peserta"])) for r in rows if r["horizon"] == h), reverse=True)
        n = sum(c for _l, c in lv)
        flat = sorted(l for l, c in lv for _ in range(c))
        med = (flat[(n - 1) // 2] + flat[n // 2]) / 2 if n else None
        out.append({"horizon": h, "level": [[l, c] for l, c in lv], "n": n, "median": med})
    return out


# ------------------------------------------------------------ utama

def main():
    tahun = datetime.now(timezone.utc).year
    errors = tarik(tahun)
    rapat = [dict(r, tahun=tahun) for r in baca("fomc_%d_rapat.csv" % tahun)]
    sep_rows, dot_rows = baca("fomc_%d_sep.csv" % tahun), baca("fomc_%d_dot.csv" % tahun)
    rilis = baca("fomc_%d_rilis.csv" % tahun)
    selesai = [r for r in rapat if r.get("status") == "selesai"]
    # Awal tahun: rapat pembanding (dan SEP terakhir) ada di arsip tahun lalu.
    if len(selesai) < 2 or not any(r["sep"] == "True" for r in selesai):
        errors += tarik(tahun - 1)
        lalu = [dict(r, tahun=tahun - 1) for r in baca("fomc_%d_rapat.csv" % (tahun - 1))]
        selesai = [r for r in lalu if r.get("status") == "selesai"] + selesai
        sep_rows += baca("fomc_%d_sep.csv" % (tahun - 1))
        dot_rows += baca("fomc_%d_dot.csv" % (tahun - 1))
        rilis = baca("fomc_%d_rilis.csv" % (tahun - 1)) + rilis

    hari_ini = datetime.now(WIB).date()

    # rapat berikut: tahun ini, lalu tahun depan dari halaman kalender yang sama
    berikut = None
    try:
        import tarik_fomc as T
        cal = open(os.path.join(HERE, "raw", str(tahun), "fomccalendars.htm"), encoding="utf8", errors="replace").read()
        for th in (tahun, tahun + 1):
            # Halaman kalender tidak urut tahun (2027 bisa ada di paling bawah): potong per judul.
            kepala = "%d FOMC Meetings" % th
            a = cal.find(kepala)
            if a < 0:
                continue
            lanjut = re.search(r"\d{4} FOMC Meetings", cal[a + len(kepala):])
            seg = cal[a:a + len(kepala) + (lanjut.start() if lanjut else len(cal))] + "%d FOMC Meetings" % (th - 1)
            for m in T.meetings_from_calendar(seg, th):
                tg = tanggal_rapat(m["bulan"], m["hari"], th)
                if tg and tg >= hari_ini and not any(re.search(r"\d{8}", u) for u in m["links"]):
                    berikut = {"tanggal": tg.isoformat(), "bulan": m["bulan"], "hari": m["hari"].replace("*", ""),
                               "sep": "*" in m["hari"], "wib": wib_14et(tg), "hari_lagi": (tg - hari_ini).days}
                    break
            if berikut:
                break
    except Exception as e:  # noqa: BLE001
        errors.append("rapat berikut: %s" % e)

    terbaru = sebelum = None
    if selesai:
        t, s = selesai[-1], (selesai[-2] if len(selesai) > 1 else None)
        d = t["tanggal_keputusan"].replace("-", "")
        bawah, atas = angka(t.get("bawah")), angka(t.get("atas"))
        ubah = round((atas - angka(s["atas"])) * 100) if s and atas is not None and angka(s.get("atas")) is not None else None
        notulen_tgl = date.fromisoformat(t["tanggal_keputusan"]) + timedelta(days=21)
        terbaru = {
            "tanggal": t["tanggal_keputusan"], "bulan": t["bulan"], "hari": t["hari"].replace("*", ""),
            "aksi": t.get("aksi"), "bawah": bawah, "atas": atas, "ubah_bp": ubah,
            "iorb": angka(t.get("iorb")), "on_rrp": angka(t.get("on_rrp")),
            "suara_setuju": t.get("suara_setuju"), "suara_menolak": t.get("suara_menolak"),
            "penentang": t.get("penentang") or "", "ketua": (t.get("ketua_konpers") or "").title(),
            "kata_inflasi": t.get("kata_inflasi") or "", "sep": t["sep"] == "True",
            "notulen": t.get("notulen_rilis") or None,
            "notulen_perkiraan": None if t.get("notulen_rilis") else wib_14et(notulen_tgl),
            "url": "https://www.federalreserve.gov/newsevents/pressreleases/monetary%sa.htm" % d,
        }
        if s:
            ds = s["tanggal_keputusan"].replace("-", "")
            lama, baru = teks(ds, "pernyataan"), teks(d, "pernyataan")
            if lama and baru:
                sebelum = dict(diff_pernyataan(lama, baru), dari=s["tanggal_keputusan"], ke=t["tanggal_keputusan"])
            else:
                errors.append("teks pernyataan %s/%s tidak ada" % (ds, d))

    sep_d = next((r["tanggal_keputusan"].replace("-", "") for r in reversed(selesai) if r["sep"] == "True"), None)
    sep = ringkas_sep(sep_rows, sep_d) if sep_d else None
    dot = ringkas_dot(dot_rows, sep_d) if sep_d else []

    pers = []
    for r in sorted(rilis, key=lambda r: r["waktu_et"], reverse=True)[:10]:
        w = datetime.fromisoformat(r["waktu_et"]).replace(tzinfo=ET).astimezone(timezone.utc)
        pers.append({"utc": w.strftime("%Y-%m-%dT%H:%M:%SZ"), "judul": r["judul"].strip(), "url": r["url"]})

    out = {
        "nama": "FOMC",
        "dibuat_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sumber": "federalreserve.gov (kalender FOMC, pernyataan, implementasi, notulen, SEP, json/ne-press)",
        "catatan": "Selisih pernyataan dihitung otomatis per kalimat lalu per kata; maknanya tidak ditafsirkan di sini. "
                   "Tanggal notulen yang belum terbit = perkiraan aturan 3 minggu setelah keputusan.",
        "rapat": [{"tanggal": r["tanggal_keputusan"] or None, "bulan": r["bulan"], "hari": r["hari"].replace("*", ""),
                   "sep": r["sep"] == "True", "status": r["status"], "aksi": r.get("aksi") or None,
                   "bawah": angka(r.get("bawah")), "atas": angka(r.get("atas")),
                   "suara": ("%s–%s" % (r["suara_setuju"], r["suara_menolak"])) if r.get("suara_setuju") else None,
                   "penentang": r.get("penentang") or ""} for r in rapat],
        "tahun": tahun,
        "berikut": berikut,
        "terbaru": terbaru,
        "selisih": sebelum,
        "sep": sep,
        "dot": dot,
        "rilis": pers,
        "errors": errors,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".tmp"
    with open(tmp, "w") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, OUT)
    print("ringkas: %s · %d B · terbaru %s · berikut %s · error: %s" % (
        OUT, os.path.getsize(OUT), terbaru and terbaru["tanggal"], berikut and berikut["tanggal"],
        "; ".join(errors) or "-"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
