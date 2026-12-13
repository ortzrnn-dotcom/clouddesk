#!/usr/bin/env python3
"""Update World Economic Forum -> site/data/wef.json.

weforum.org tidak menyediakan RSS atau API publik, dan server-nya menolak pengambilan
otomatis (HTTP 403, dicek 13 Des 2026). Blokir itu TIDAK ditembus (misalnya dengan UA
browser). Sumbernya Google News RSS yang dibatasi ke site:weforum.org: judul, tanggal
terbit, tautan. Isi artikel tidak diambil.

Riwayat 30 hari disimpan di JSON itu sendiri, jadi tiap artikel punya
`pertama_dilihat_utc` (kapan pipeline ini pertama menemukannya). Topik ditebak dari kata
di judul, hanya untuk penyaringan di dashboard, bukan penilaian isi. Stdlib saja.
"""

import json
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "site", "data", "wef.json")

GN = "https://news.google.com/rss/search?q=%s&hl=en-US&gl=US&ceid=US:en"
KUERI = [
    ("semua", "site:weforum.org when:7d"),
    ("makro", 'site:weforum.org (economy OR economic OR inflation OR "central bank" OR "interest rates" '
              "OR trade OR tariffs OR geopolitics OR finance OR debt OR gold OR markets) when:30d"),
]
SIMPAN_HARI = 30
MAKS = 400

# Urutan = prioritas topik utama. Pola ASCII saja (lihat README: editor web).
TOPIK = [
    ("Ekonomi & keuangan", r"econom|growth|inflation|interest rate|central bank|financ|\bbanks?\b|debt|invest|saving"
                           r"|market|\bgdp\b|recession|monetary|fiscal|\btax|currenc|dollar|\bgold\b|commodit|prices?\b"
                           r"|business|enterprise|value chain|manufactur|industr"),
    ("Geopolitik & perdagangan", r"geopolit|trade|tariff|\bwar\b|conflict|sanction|security|china|russia|ukraine"
                                 r"|middle east|supply chain|election|globali[sz]"),
    ("AI & teknologi", r"\bai\b|artificial intelligence|\btech|digital|cyber|quantum|automation|robot|semiconductor"),
    ("Iklim & energi", r"climate|energy|carbon|emission|net.zero|nature|water|\boil\b|\bgas\b|renewable|biodiversity"),
    ("Davos", r"davos|annual meeting"),
    ("Kerja & masyarakat", r"\bjobs?\b|work|skills|employ|health|education|ageing|aging|gender|inequal|poverty"),
]
LAPORAN = r"\breport\b|\boutlook\b|\bindex\b|white paper|insight report|\bbarometer\b"


def ambil(kueri):
    # UA bawaan Python; Google News RSS memang disediakan untuk dibaca pembaca feed.
    url = GN % urllib.parse.quote(kueri)
    with urllib.request.urlopen(url, timeout=45) as r:
        root = ET.fromstring(r.read())
    out = []
    for it in root.iter("item"):
        judul = (it.findtext("title") or "").strip()
        sumber = (it.findtext("source") or "").strip()
        if sumber and sumber != "World Economic Forum":
            continue
        judul = re.sub(r"\s+-\s+World Economic Forum$", "", judul)
        judul = re.sub(r"[^\S\n]+", " ", judul).strip()
        try:
            t = parsedate_to_datetime(it.findtext("pubDate")).astimezone(timezone.utc)
        except (TypeError, ValueError):
            continue
        out.append({"judul": judul, "link": (it.findtext("link") or "").strip(),
                    "terbit_utc": t.strftime("%Y-%m-%dT%H:%M:%SZ")})
    return out


def bukan_artikel(judul):
    """Halaman profil orang/organisasi dan halaman situs ikut terindeks Google News
    (mis. 'Cortney Harding', 'Ethiopia', 'Careers'). Judul artikel WEF hampir selalu
    5 kata atau lebih, atau berisi ':' / nama laporan."""
    if not judul or judul.startswith("-") or re.search(r"\|\s*(profile|home)\b|organization details", judul, re.I):
        return True
    laporan = re.search(LAPORAN, judul, re.I)
    kata = re.findall(r"[^\W_]+(?:['-][^\W_]+)*", judul)
    if len(kata) < 5 and ":" not in judul and not laporan:
        return True
    # nama diri: semua kata berhuruf besar, pendek, tanpa tanda tanya/titik dua
    if (len(kata) <= 6 and not laporan and not re.search(r"[:?]", judul)
            and all(k[0].isupper() or k[0].isdigit() for k in kata)):
        return True
    return False


def klasifikasi(judul):
    j = judul.lower()
    topik = [n for n, pola in TOPIK if re.search(pola, j)]
    return (topik or ["Lainnya"]), ("laporan" if re.search(LAPORAN, j) else "artikel")


def kunci(judul):
    return re.sub(r"[^a-z0-9]+", " ", judul.lower()).strip()


def main():
    sekarang = datetime.now(timezone.utc)
    s_iso = sekarang.strftime("%Y-%m-%dT%H:%M:%SZ")
    lama = {}
    if os.path.exists(OUT):
        try:
            for x in json.load(open(OUT, encoding="utf8")).get("artikel", []):
                lama[kunci(x["judul"])] = x
        except (ValueError, KeyError):
            lama = {}

    errors, baru = [], {}
    for nama, q in KUERI:
        try:
            for x in ambil(q):
                baru.setdefault(kunci(x["judul"]), x)
            print("  %-6s : %d judul" % (nama, len(baru)))
        except Exception as e:  # noqa: BLE001
            errors.append("Google News RSS (%s): %s" % (nama, e))
            print("  ! %s: %s" % (nama, e), file=sys.stderr)

    if not baru and errors:
        # Semua kueri gagal: pertahankan data lama, laporkan error (penjaga membuka issue).
        artikel = list(lama.values())
    else:
        gabung = {k: x for k, x in lama.items() if not bukan_artikel(x["judul"])}
        for k, x in baru.items():
            if bukan_artikel(x["judul"]):
                continue
            topik, jenis = klasifikasi(x["judul"])
            x.update(topik=topik, jenis=jenis,
                     # run pertama (belum ada riwayat): pakai waktu terbit, supaya tidak semua "baru"
                     pertama_dilihat_utc=lama.get(k, {}).get("pertama_dilihat_utc", s_iso if lama else x["terbit_utc"]))
            gabung[k] = x
        for x in gabung.values():  # aturan topik bisa berubah: klasifikasi ulang semuanya
            x["topik"], x["jenis"] = klasifikasi(x["judul"])
        batas = (sekarang - timedelta(days=SIMPAN_HARI)).strftime("%Y-%m-%dT%H:%M:%SZ")
        artikel = [x for x in gabung.values() if x["terbit_utc"] >= batas]

    artikel.sort(key=lambda x: x["terbit_utc"], reverse=True)
    artikel = artikel[:MAKS]
    hitung = {}
    for x in artikel:
        for t in x["topik"]:
            hitung[t] = hitung.get(t, 0) + 1
    d = {
        "nama": "World Economic Forum",
        "dibuat_utc": s_iso,
        "sumber": "Google News RSS (site:weforum.org); weforum.org sendiri tanpa RSS/API dan memblokir bot",
        "catatan": "Judul dan tautan saja; topik ditebak dari kata di judul. Tanggal = waktu terbit menurut Google News.",
        "jumlah": len(artikel),
        "jumlah_7h": sum(1 for x in artikel if x["terbit_utc"] >= (sekarang - timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")),
        "topik": [{"nama": n, "n": hitung.get(n, 0)} for n, _ in TOPIK] + [{"nama": "Lainnya", "n": hitung.get("Lainnya", 0)}],
        "artikel": artikel,
        "errors": errors,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    print("wef.json: %d artikel (%d dalam 7 hari), %d error" % (d["jumlah"], d["jumlah_7h"], len(errors)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
