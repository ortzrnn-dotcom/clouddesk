#!/usr/bin/env python3
"""Berita NBC News -> site/data/nbc.json.

Sumber utama: RSS resmi NBC News (feeds.nbcnews.com), lima feed: top stories, politics,
business, world, us-news. Tiap feed hanya memuat 25 item terakhir, jadi pipeline jalan
tiap 3 jam dan riwayat 14 hari disimpan di JSON itu sendiri (`pertama_dilihat_utc` =
kapan pipeline pertama menemukannya). Tambahan: Google News RSS `site:nbcnews.com` per
kelompok topik (perang/Iran, minyak/emas, ekonomi/Fed, politik), karena feed NBC jarang
memuat topik itu; judul yang sama digabung dan tautan NBC langsung diutamakan.
Yang disimpan: judul, ringkasan singkat dari feed, tanggal, tautan. Isi artikel tidak diambil.

Kategori (perang, Iran, minyak, emas, ekonomi, suku bunga, Fed, presiden AS,
pemerintahan, partai & Kongres) ditebak dari kata di judul + ringkasan + seksi URL
NBC, hanya untuk penyaringan di dashboard, bukan penilaian isi. Stdlib saja.
"""

import html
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
OUT = os.path.join(ROOT, "site", "data", "nbc.json")

FEED = "https://feeds.nbcnews.com/nbcnews/public/%s"
FEEDS = [("Top stories", "news"), ("Politics", "politics"), ("Business", "business"),
         ("World", "world"), ("U.S. news", "us-news")]
GN = "https://news.google.com/rss/search?q=%s&hl=en-US&gl=US&ceid=US:en"
GN_KUERI = [
    ("perang", "site:nbcnews.com (war OR iran OR missile OR military OR ukraine OR israel OR strikes) when:7d"),
    ("komoditas", 'site:nbcnews.com (oil OR crude OR opec OR "gas prices" OR gold OR bullion) when:14d'),
    ("ekonomi", 'site:nbcnews.com (economy OR inflation OR "federal reserve" OR "interest rates" OR tariffs '
                "OR jobs OR stocks OR recession) when:7d"),
    ("politik", 'site:nbcnews.com (trump OR "white house" OR administration OR republicans OR democrats '
                "OR congress OR senate OR \"executive order\") when:7d"),
]
SIMPAN_HARI = 14
MAKS = 600
# Seksi yang bukan berita (belanja, hiburan, olahraga) dibuang.
BUANG_SEKSI = r"^(select|shopping|pop-culture|sports|food|better|style|nbcblk|nbc-out|think)(/|$)"

# Urutan = urutan tombol di dashboard. Tiap kategori: (nama, pola teks, pola seksi URL).
# Pola ASCII saja (lihat README: editor web). (?-i:Fed) = "Fed" huruf besar saja, bukan "fed up".
KATEGORI = [
    ("Perang", r"\bwars?\b|warfare|military|troops|missiles?|airstrikes?|air strikes?|drone (strike|attack)s?"
               r"|ceasefire|cease-fire|invasion|invade|pentagon|hegseth|\bnato\b|\bukrain|\brussia|\bputin|\bgaza"
               r"|hamas|hezbollah|houthi|idf\b|battlefield|shelling|\bbomb",
     r"^(world/(ukraine|russia|middle-east|israel|iran)|politics/national-security)"),
    ("Iran", r"\biran|tehran|khamenei|irgc|hormuz|persian gulf", r"^world/iran"),
    ("Minyak", r"\boil (price|prices|revenue|exports?|production|output|markets?|tankers?|fields?|supply|suppl\w+"
               r"|compan\w+|giants?|rises|falls|jumps|surges|spikes|soars|tumbles|slides|embargo)"
               r"|oil and gas|crude|opec|gasoline|gas prices|\bbrent\b|petroleum|refiner|barrels? of|diesel"
               r"|fuel prices|jet fuel|energy prices|strait of hormuz", None),
    ("Emas", r"\bgold (price|prices|futures|market|rall\w*|reserves?|hits|surges|soars|jumps|tops|record)"
             r"|price of gold|\bbullion|precious metals?|gold and silver|silver and gold", None),
    ("Ekonomi", r"econom|inflation|recession|\bgdp\b|jobs report|unemployment|jobless|payrolls?|layoffs?"
                r"|tariffs?|trade (deal|war)|consumer|retail sales|\bstocks?\b|wall street|\bdow\b|s&p|nasdaq"
                r"|\bmarkets?\b|prices|affordab|deficit|debt ceiling|national debt|\bbudget|shutdown|\btax"
                r"|wages?\b|cost of living|housing market",
     r"^business/(economy|markets)"),
    ("Suku bunga", r"interest rates?|rate cuts?|rate hikes?|cut rates|raise[sd]? rates|mortgage rates?"
                   r"|borrowing costs?|treasury yields?|bond yields?|\byields\b", None),
    ("The Fed", r"federal reserve|(?-i:\bFed\b)|\bfomc\b|powell|warsh|fed chair", None),
    ("Presiden AS", r"\btrump|white house|oval office|executive orders?|\bpardon",
     r"^politics/(donald-trump|white-house)"),
    ("Pemerintahan & kebijakan", r"administration|executive orders?|justice department|\bdoj\b|\bdhs\b|\bice\b"
                                 r"|immigration|deport|border|cabinet|secretary|\bagenc(y|ies)\b|regulat"
                                 r"|\bpolic(y|ies)\b|federal (judge|court|workers?|funding|government|employees)"
                                 r"|supreme court|kennedy jr|bessent|rubio|hegseth|noem|lutnick|vance\b",
     r"^politics/(trump-administration|justice-department|supreme-court|national-security|immigration|jd-vance)"),
    ("Partai & Kongres", r"democrat|republican|\bgop\b|\bdnc\b|\brnc\b|congress|\bhouse\b|senate|senators?"
                         r"|speaker|schumer|jeffries|thune|midterms?|primar(y|ies)|runoffs?|elections?|ballot"
                         r"|redistrict|caucus|filibuster|lawmakers",
     r"^politics/(congress|2026-election|2028-election|elections)"),
]


def bersih(s):
    s = html.unescape(re.sub(r"<[^>]+>", " ", s or ""))
    return re.sub(r"[^\S\n]+", " ", s).strip()


def ambil(slug):
    # RSS resmi NBC; UA bawaan Python (feed memang disediakan untuk pembaca feed).
    with urllib.request.urlopen(FEED % slug, timeout=45) as r:
        root = ET.fromstring(r.read())
    out = []
    for it in root.iter("item"):
        link = (it.findtext("link") or "").strip()
        judul = bersih(it.findtext("title"))
        if not link or not judul:
            continue
        try:
            t = parsedate_to_datetime(it.findtext("pubDate")).astimezone(timezone.utc)
        except (TypeError, ValueError):
            continue
        ringkas = bersih(it.findtext("description"))
        if len(ringkas) > 240:
            ringkas = ringkas[:237].rsplit(" ", 1)[0] + "..."
        out.append({"judul": judul, "ringkas": ringkas, "link": link,
                    "terbit_utc": t.strftime("%Y-%m-%dT%H:%M:%SZ")})
    return out


def ambil_gn(kueri):
    # Google News RSS memang disediakan untuk dibaca pembaca feed; hanya sumber "NBC News".
    with urllib.request.urlopen(GN % urllib.parse.quote(kueri), timeout=45) as r:
        root = ET.fromstring(r.read())
    out = []
    for it in root.iter("item"):
        if (it.findtext("source") or "").strip() != "NBC News":
            continue
        judul = re.sub(r"\s+-\s+NBC News$", "", bersih(it.findtext("title")))
        try:
            t = parsedate_to_datetime(it.findtext("pubDate")).astimezone(timezone.utc)
        except (TypeError, ValueError):
            continue
        if judul:
            out.append({"judul": judul, "ringkas": "", "link": (it.findtext("link") or "").strip(),
                        "terbit_utc": t.strftime("%Y-%m-%dT%H:%M:%SZ")})
    return out


def kunci(judul):
    return re.sub(r"[^a-z0-9]+", " ", judul.lower()).strip()


def kata(judul):
    return set(w for w in kunci(judul).split() if len(w) > 2)


def mirip(a, b):
    """Jaccard kata judul: versi judul lain dari berita yang sama (Google News sering
    memuat judul alternatif NBC)."""
    ka, kb = kata(a), kata(b)
    return len(ka & kb) / max(1, len(ka | kb))


def nbc_langsung(x):
    return "nbcnews.com/" in x.get("link", "")


def seksi(link):
    if "nbcnews.com/" not in link:
        return "google-news"
    bag = re.sub(r"^https?://[^/]+/", "", link).split("/")
    return "/".join(bag[:2]) if len(bag) > 2 else bag[0]


def klasifikasi(x):
    teks, sek = x["judul"] + " " + x.get("ringkas", ""), seksi(x["link"])
    kat = [n for n, pola, pola_sek in KATEGORI
           if re.search(pola, teks, re.I) or (pola_sek and re.search(pola_sek, sek))]
    jenis = "video" if re.search(r"(^|/)video(/|$)", sek) or "/video/" in x["link"] else "artikel"
    return (kat or ["Lainnya"]), jenis, sek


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

    def tambah(x, nama):
        k = kunci(x["judul"])
        y = baru.get(k)
        if y is None:
            baru[k] = dict(x, feed=[nama])
            return
        if nama not in y["feed"]:
            y["feed"].append(nama)
        if nbc_langsung(x) and not nbc_langsung(y):  # tautan NBC langsung menang atas Google News
            y.update(link=x["link"], ringkas=x["ringkas"], terbit_utc=x["terbit_utc"])

    for nama, slug in FEEDS:
        try:
            xs = ambil(slug)
            for x in xs:
                tambah(x, nama)
            print("  %-11s: %d item" % (nama, len(xs)))
        except Exception as e:  # noqa: BLE001
            errors.append("NBC RSS (%s): %s" % (nama, e))
            print("  ! %s: %s" % (nama, e), file=sys.stderr)
    for nama, q in GN_KUERI:
        try:
            xs = ambil_gn(q)
            for x in xs:
                tambah(x, "Google News")
            print("  GN %-8s: %d judul" % (nama, len(xs)))
        except Exception as e:  # noqa: BLE001
            errors.append("Google News RSS (%s): %s" % (nama, e))
            print("  ! GN %s: %s" % (nama, e), file=sys.stderr)

    batas = (sekarang - timedelta(days=SIMPAN_HARI)).strftime("%Y-%m-%dT%H:%M:%SZ")
    if not baru and errors:
        # Semua feed gagal: pertahankan data lama, laporkan error (penjaga membuka issue).
        artikel = list(lama.values())
    else:
        gabung = dict(lama)
        for k, x in baru.items():
            if re.search(BUANG_SEKSI, seksi(x["link"])):
                continue
            ada = lama.get(k, {})
            x["feed"] = sorted(set(x["feed"]) | set(ada.get("feed", [])))
            if nbc_langsung(ada) and not nbc_langsung(x):  # jangan turunkan tautan NBC dari run lalu
                x.update(link=ada["link"], ringkas=ada.get("ringkas", ""), terbit_utc=ada["terbit_utc"])
            # run pertama (belum ada riwayat): pakai waktu terbit, supaya tidak semua "baru"
            x["pertama_dilihat_utc"] = ada.get("pertama_dilihat_utc", s_iso if lama else x["terbit_utc"])
            gabung[k] = x
        for x in gabung.values():  # aturan kategori bisa berubah: klasifikasi ulang semuanya
            x["kategori"], x["jenis"], x["seksi"] = klasifikasi(x)
        # Judul Google News hanya dipakai bila masuk salah satu kategori dan bukan versi lain
        # dari berita yang sudah ada (tautan NBC langsung diproses dulu).
        urut = sorted(gabung.values(), key=lambda x: (not nbc_langsung(x), x["terbit_utc"]))
        artikel = []
        for x in urut:
            if x["terbit_utc"] < batas:
                continue
            if not nbc_langsung(x):
                if x["kategori"] == ["Lainnya"]:
                    continue
                t = datetime.strptime(x["terbit_utc"], "%Y-%m-%dT%H:%M:%SZ")
                if any(mirip(x["judul"], y["judul"]) >= 0.45
                       and abs((datetime.strptime(y["terbit_utc"], "%Y-%m-%dT%H:%M:%SZ") - t).days) <= 2
                       for y in artikel):
                    continue
            artikel.append(x)

    artikel.sort(key=lambda x: x["terbit_utc"], reverse=True)
    artikel = artikel[:MAKS]
    hitung = {}
    for x in artikel:
        for k in x["kategori"]:
            hitung[k] = hitung.get(k, 0) + 1
    h1 = (sekarang - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    d = {
        "nama": "NBC News",
        "dibuat_utc": s_iso,
        "sumber": "RSS resmi NBC News (feeds.nbcnews.com: " + ", ".join(s for _, s in FEEDS)
                  + ") + Google News RSS site:nbcnews.com",
        "catatan": "Judul, ringkasan feed, dan tautan; kategori ditebak dari kata dan seksi URL. "
                   "Feed NBC hanya memuat 25 item terakhir, jadi riwayat 14 hari dikumpulkan tiap 3 jam; "
                   "judul dari Google News tanpa ringkasan.",
        "jumlah": len(artikel),
        "jumlah_24j": sum(1 for x in artikel if x["terbit_utc"] >= h1),
        "kategori": [{"nama": n, "n": hitung.get(n, 0)} for n, _, _ in KATEGORI]
                    + [{"nama": "Lainnya", "n": hitung.get("Lainnya", 0)}],
        "artikel": artikel,
        "errors": errors,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    print("nbc.json: %d artikel (%d dalam 24 jam), %d error" % (d["jumlah"], d["jumlah_24j"], len(errors)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
