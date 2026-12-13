#!/usr/bin/env python3
"""Rilis resmi The Fed dan White House -> site/data/fed.json + site/data/wh.json.

Sumbernya RSS resmi yang memang disediakan kedua situs (dicek 13 Des 2026):
  Fed  federalreserve.gov/feeds/<feed>.xml   (daftar: federalreserve.gov/feeds/feeds.htm)
  WH   whitehouse.gov/news/feed/ + whitehouse.gov/presidential-actions/feed/
Tiap feed hanya memuat ±15-30 item terakhir, jadi riwayat disimpan di JSON itu sendiri
(`pertama_dilihat_utc` = kapan pipeline pertama menemukannya). Yang disimpan: judul,
ringkasan pendek dari feed, tanggal, tautan, kategori. Isi dokumen tidak diambil.

Kategori Fed = feed asalnya. Kategori WH = kategori resmi di feed WH (Executive Orders,
Proclamations, ...). Topik (tarif, energi, Iran, fiskal, ...) ditebak dari kata di judul +
ringkasan, hanya untuk penyaringan di dashboard, bukan penilaian isi. Stdlib saja.
"""

import html
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(ROOT, "site", "data")
UA = "clouddesk-dashboard/1.0 (+https://github.com/ortzrnn-dotcom/clouddesk)"

FED = "https://www.federalreserve.gov/feeds/%s.xml"
# (kategori, feed). Urutan = prioritas kalau satu rilis muncul di dua feed.
FED_FEEDS = [
    ("Kebijakan moneter", "press_monetary"),
    ("Kesaksian di Kongres", "testimony"),
    ("Pidato", "speeches"),
    ("Regulasi & pengawasan bank", "press_bcreg"),
    ("Penegakan hukum", "press_enforcement"),
    ("Rilis lain", "press_other"),
    ("Riset (FEDS Notes)", "feds_notes"),
]
WH_FEEDS = ["https://www.whitehouse.gov/presidential-actions/feed/", "https://www.whitehouse.gov/news/feed/"]
# Kategori resmi WH -> nama tampilan. Urutan = prioritas (item WH bisa punya beberapa kategori).
WH_KATEGORI = [
    ("Executive Orders", "Perintah eksekutif"),
    ("Presidential Memoranda", "Memorandum presiden"),
    ("Proclamations", "Proklamasi"),
    ("Nominations & Appointments", "Nominasi & penunjukan"),
    ("Fact Sheets", "Fact sheet"),
    ("Briefings & Statements", "Briefing & pernyataan"),
    ("Releases", "Rilis"),
    ("Articles", "Artikel"),
    ("Presidential Actions", "Tindakan presiden lain"),
]
TOPIK = [
    ("Tarif & dagang", r"tariff|\btrade\b|imports?\b|exports?\b|section 232|section 301|reciprocal|customs|ustr\b|\bdumping"),
    ("Energi & minyak", r"\benergy|\boil\b|crude|petroleum|\bgas\b|natural gas|\blng\b|drilling|pipeline|refiner|opec|strategic petroleum"),
    ("Iran & Timur Tengah", r"\biran|tehran|israel|gaza|hamas|hezbollah|houthi|middle east|hormuz|saudi|qatar|\buae\b|yemen|syria|iraq"),
    ("Ekonomi & fiskal", r"budget|appropriation|\bdebt|deficit|\btax|shutdown|continuing|treasury|economy|economic|inflation|jobs?\b|wages?"),
    ("Suku bunga & moneter", r"interest rates?|federal funds|policy rate|\bfomc|monetary policy|discount rate|balance sheet"),
    ("Pertahanan & keamanan", r"defense|military|armed forces|\bwar\b|national security|nuclear|missile|pentagon|\bnato|sanction"),
    ("Imigrasi & perbatasan", r"immigra|border|deport|asylum|\bvisa|cartel"),
    ("Emas & logam", r"\bgold\b|bullion|precious metal|critical mineral|rare earth|\bmining|\bcopper|\bsilver\b"),
]
SIMPAN_HARI = {"fed": 120, "wh": 60}
MAKS = 400


def bersih(teks, n=280):
    t = re.sub(r"<[^>]+>", " ", html.unescape(teks or ""))
    t = re.sub(r"\s+", " ", html.unescape(t)).strip()
    return t if len(t) <= n else t[: n - 1].rsplit(" ", 1)[0] + "…"


def iso(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ambil(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=45) as r:
        root = ET.fromstring(r.read())
    out = []
    for it in root.iter("item"):
        judul = bersih(it.findtext("title"), 400)
        link = (it.findtext("link") or "").strip()
        if not judul or not link:
            continue
        try:
            t = iso(parsedate_to_datetime((it.findtext("pubDate") or "").strip()))
        except (TypeError, ValueError):
            t = None
        out.append({"judul": judul, "link": link, "terbit_utc": t,
                    "ringkas": bersih(it.findtext("description")),
                    "kat_feed": [bersih(c.text, 80) for c in it.findall("category") if c.text]})
    return out


def topik(teks):
    t = teks.lower()
    return [n for n, pola in TOPIK if re.search(pola, t)]


def gabung(nama, baru, sekarang, errors, sumber, catatan, kategori):
    """Gabung item baru dengan riwayat di JSON lama (kunci = link), buang yang lebih tua dari SIMPAN_HARI."""
    path = os.path.join(DATA, nama + ".json")
    lama = {}
    if os.path.exists(path):
        try:
            lama = {x["link"]: x for x in json.load(open(path, encoding="utf8")).get("item", [])}
        except (ValueError, KeyError):
            lama = {}
    s_iso = iso(sekarang)
    for x in baru:
        x["pertama_dilihat_utc"] = lama.get(x["link"], {}).get("pertama_dilihat_utc", s_iso)
        lama[x["link"]] = x
    batas = iso(sekarang - timedelta(days=SIMPAN_HARI[nama]))
    item = [x for x in lama.values() if (x.get("terbit_utc") or x["pertama_dilihat_utc"]) >= batas]
    item.sort(key=lambda x: x.get("terbit_utc") or x["pertama_dilihat_utc"], reverse=True)
    item = item[:MAKS]
    jam24 = iso(sekarang - timedelta(hours=24))
    d = {
        "nama": nama, "dibuat_utc": s_iso, "sumber": sumber, "catatan": catatan,
        "jumlah": len(item), "jumlah_24j": sum(1 for x in item if (x.get("terbit_utc") or "") >= jam24),
        "kategori": [{"nama": k, "n": sum(1 for x in item if x["kategori"] == k)} for k in kategori],
        "topik": [{"nama": k, "n": sum(1 for x in item if k in x["topik"])} for k, _ in TOPIK],
        "item": item, "errors": errors,
    }
    with open(path, "w", encoding="utf8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    print("%s.json: %d item (%d baru 24 jam), %d error" % (nama, len(item), d["jumlah_24j"], len(errors)))


def main():
    sekarang = datetime.now(timezone.utc)
    os.makedirs(DATA, exist_ok=True)

    # ---- Fed
    errors, per_link = [], {}
    for kat, feed in FED_FEEDS:
        try:
            xs = ambil(FED % feed)
        except Exception as e:  # noqa: BLE001
            errors.append("Fed %s: %s" % (feed, e))
            continue
        for x in xs:
            if x["link"] in per_link:  # sudah masuk lewat feed berprioritas lebih tinggi
                continue
            x["kategori"], x["feed"] = kat, feed
            x["topik"] = topik(x["judul"] + " " + x["ringkas"])
            x.pop("kat_feed", None)
            per_link[x["link"]] = x
        print("  Fed %-18s %d item" % (feed, len(xs)))
    if per_link or not errors:
        gabung("fed", list(per_link.values()), sekarang, errors,
               "RSS resmi federalreserve.gov/feeds (siaran pers, pidato, kesaksian, FEDS Notes)",
               "Kategori = feed resmi asal rilis. Pernyataan FOMC, notulen, dan dot plot ada juga di tab FOMC.",
               [k for k, _ in FED_FEEDS])

    # ---- White House
    errors, per_link = [], {}
    for url in WH_FEEDS:
        try:
            xs = ambil(url)
        except Exception as e:  # noqa: BLE001
            errors.append("WH %s: %s" % (url, e))
            continue
        for x in xs:
            kf = x.pop("kat_feed")
            if x["link"] in per_link:
                continue
            x["kategori"] = next((tampil for resmi, tampil in WH_KATEGORI if resmi in kf), "Lainnya")
            x["kategori_resmi"] = kf
            x["topik"] = topik(x["judul"] + " " + x["ringkas"])
            per_link[x["link"]] = x
        print("  WH  %-50s %d item" % (url, len(xs)))
    if per_link or not errors:
        gabung("wh", list(per_link.values()), sekarang, errors,
               "RSS resmi whitehouse.gov (news + presidential-actions)",
               "Kategori = kategori resmi di situs White House. Topik ditebak dari kata kunci, hanya untuk menyaring.",
               [t for _, t in WH_KATEGORI] + ["Lainnya"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
