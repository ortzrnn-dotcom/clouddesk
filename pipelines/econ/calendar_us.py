#!/usr/bin/env python3
"""
calendar_us — kalender rilis data ekonomi US.

investing.com TIDAK dipakai: HTTP 403, dan scraping-nya melanggar ToS mereka.
Website BLS juga memblokir bot (403 untuk semua halaman jadwal), walaupun API-nya
terbuka. Jadi kalender ini dibangun dari sumber yang benar-benar boleh dan bisa:

  FOMC        federalreserve.gov  -> tanggal PASTI, diparse dari halaman resmi
  FRED        tanggal rilis SEBENARNYA: API releases kalau FRED_API_KEY ada, kalau tidak
              halaman publik fred.stlouisfed.org/releases/calendar (tanpa kunci)
  Aturan      NFP, ISM -> dihitung pasti dari kalender (Jumat pertama, hari kerja ke-N)
              CPI/PPI/PCE/Retail/GDP -> POLA PERKIRAAN, ditandai jelas

Kolom `certainty` membedakan ketiganya: exact / computed / estimated.
Jangan pakai baris `estimated` untuk keputusan yang sensitif waktu tanpa verifikasi.

    python3 calendar_us.py            # tulis CSV + tampilkan 14 hari ke depan
    python3 calendar_us.py --weeks 4  # jendela lebih panjang
"""

import argparse
import calendar as cal
import csv
import json
import os
import re
import sys
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "macrodesk"))
from macro_inti import _get, _safe  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "calendar_us.csv")

MONTHS = {m: i for i, m in enumerate(cal.month_name) if m}

# Rilis FRED yang relevan. Kalau FRED_API_KEY aktif, tanggalnya PASTI dan
# menggantikan aturan perkiraan dengan nama di kolom "supersedes".
FRED_RELEASES = {
    10:  ("CPI",                        "BLS", "08:30", "CPI"),
    46:  ("PPI",                        "BLS", "08:30", "PPI"),
    50:  ("Employment Situation (NFP)", "BLS", "08:30", "Employment Situation (NFP)"),
    54:  ("PCE / Personal Income",      "BEA", "08:30", "PCE / Personal Income"),
    53:  ("GDP",                        "BEA", "08:30", "GDP (advance/2nd/3rd)"),
    192: ("JOLTS",                      "BLS", "10:00", None),
    13:  ("Industrial Production",      "Fed", "09:15", None),
}

# Rilis berulang. time_et = waktu rilis New York. certainty: computed | estimated
RECURRING = [
    ("Employment Situation (NFP)", "BLS",  "08:30", "first_friday",  "computed"),
    ("ISM Manufacturing PMI",      "ISM",  "10:00", "bizday:1",      "computed"),
    ("ISM Services PMI",           "ISM",  "10:00", "bizday:3",      "computed"),
    ("CPI",                        "BLS",  "08:30", "dom:~12",       "estimated"),
    ("PPI",                        "BLS",  "08:30", "dom:~15",       "estimated"),
    ("Retail Sales",               "Census", "08:30", "dom:~16",     "estimated"),
    ("S&P Global Flash PMI",       "S&P",  "09:45", "dom:~23",       "estimated"),
    ("GDP (advance/2nd/3rd)",      "BEA",  "08:30", "dom:~27",       "estimated"),
    ("PCE / Personal Income",      "BEA",  "08:30", "dom:~28",       "estimated"),
]


def first_friday(y, m):
    d = date(y, m, 1)
    return d + timedelta(days=(4 - d.weekday()) % 7)


def nth_bizday(y, m, n):
    d, c = date(y, m, 1), 0
    while True:
        if d.weekday() < 5:
            c += 1
            if c == n:
                return d
        d += timedelta(days=1)


def resolve(rule, y, m):
    if rule == "first_friday":
        return first_friday(y, m)
    if rule.startswith("bizday:"):
        return nth_bizday(y, m, int(rule.split(":")[1]))
    if rule.startswith("dom:~"):
        day = min(int(rule.split("~")[1]), cal.monthrange(y, m)[1])
        d = date(y, m, day)
        while d.weekday() > 4:  # geser ke hari kerja berikutnya
            d += timedelta(days=1)
        return d
    return None


# ---------------------------------------------------------------- FOMC

def fetch_fomc():
    t = _get("https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm")
    out = []
    panels = re.split(r">(\d{4}) FOMC Meetings<", t)
    for i in range(1, len(panels) - 1, 2):
        year = int(panels[i])
        body = panels[i + 1]
        pairs = re.findall(
            r'fomc-meeting__month[^>]*>\s*(?:<strong>)?([A-Za-z]+)(?:/[A-Za-z]+)?'
            r'(?:</strong>)?\s*</div>\s*<div[^>]*fomc-meeting__date[^>]*>\s*([\d–\-]+)',
            body)
        for mon, days in pairs:
            m = MONTHS.get(mon)
            if not m:
                continue
            last = re.split(r"[–\-]", days.strip())[-1]
            if not last.isdigit():
                continue
            try:
                out.append({"date": date(year, m, int(last)).isoformat(),
                            "event": "FOMC statement + rate decision",
                            "source": "Federal Reserve", "time_et": "14:00",
                            "certainty": "exact"})
            except ValueError:
                pass
    return out


# ---------------------------------------------------------------- FRED (opsional)

def fetch_fred_releases(key, start, end):
    """Tanggal rilis SEBENARNYA, per release_id. Endpoint releases/dates global
    mengembalikan 331 rilis termasuk yang tak relevan, jadi disaring di sumber."""
    rows, superseded = [], set()
    for rid, (name, src, t_et, sup) in FRED_RELEASES.items():
        try:
            d = json.loads(_get(
                "https://api.stlouisfed.org/fred/release/dates"
                "?release_id=%d&api_key=%s&file_type=json&realtime_start=%s"
                "&realtime_end=%s&include_release_dates_with_no_data=true"
                "&limit=100&sort_order=asc" % (rid, key, start, end)))
        except Exception as e:  # noqa: BLE001
            print("  ! FRED release %d (%s): %s" % (rid, name, e), file=sys.stderr)
            continue
        got = d.get("release_dates", [])
        for r in got:
            rows.append({"date": r["date"], "event": name, "source": src + " (FRED)",
                         "time_et": t_et, "certainty": "exact"})
        if sup and got:
            superseded.add(sup)
    return rows, superseded


def fetch_fred_calendar_html(start, end):
    """Cadangan tanpa kunci: halaman publik fred.stlouisfed.org/releases/calendar?rid=N&y=YYYY
    memuat semua tanggal rilis satu release dalam setahun (termasuk yang akan datang).
    Jam di halaman itu waktu Central; jam ET tetap diambil dari FRED_RELEASES."""
    # User-Agent bawaan Python, BUKAN _get: CDN FRED men-timeout UA bergaya browser (lihat fred_csv.py).
    import urllib.request
    from concurrent.futures import ThreadPoolExecutor
    rows, superseded = [], set()
    d0, d1 = date.fromisoformat(start), date.fromisoformat(end)
    tugas = [(rid, y) for rid in FRED_RELEASES for y in range(d0.year, d1.year + 1)]

    def ambil(rid_y):
        try:
            with urllib.request.urlopen("https://fred.stlouisfed.org/releases/calendar?rid=%d&y=%d" % rid_y,
                                        timeout=45) as r:
                return rid_y, r.read().decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            print("  ! FRED kalender rid=%d %d: %s" % (rid_y + (e,)), file=sys.stderr)
            return rid_y, ""

    with ThreadPoolExecutor(4) as ex:
        halaman = dict(ex.map(ambil, tugas))
    for rid, (name, src, t_et, sup) in FRED_RELEASES.items():
        got = 0
        for y in range(d0.year, d1.year + 1):
            t = halaman.get((rid, y), "")
            for mon, day, yr in re.findall(r"font-weight: bold;\">[A-Za-z]+ ([A-Za-z]+) (\d{1,2}), (\d{4})<", t):
                try:
                    d = date(int(yr), MONTHS[mon], int(day))
                except (KeyError, ValueError):
                    continue
                if d0 <= d <= d1:
                    rows.append({"date": d.isoformat(), "event": name, "source": src + " (FRED)",
                                 "time_et": t_et, "certainty": "exact"})
                    got += 1
        if sup and got:
            superseded.add(sup)
    return rows, superseded


# ---------------------------------------------------------------- build

def build(weeks):
    today = date.today()
    end = today + timedelta(weeks=weeks)
    rows = []

    fomc, err = _safe(fetch_fomc)
    if err:
        print("  ! FOMC: %s" % err, file=sys.stderr)
    else:
        rows += fomc
        print("  FOMC     : %d pertemuan diparse" % len(fomc))

    superseded = set()
    key = os.environ.get("FRED_API_KEY", "").strip()
    if key:
        res, err = _safe(fetch_fred_releases, key, today.isoformat(), end.isoformat())
        if err:
            print("  ! FRED releases: %s" % err, file=sys.stderr)
        else:
            fr, superseded = res
            rows += fr
            print("  FRED     : %d tanggal rilis PASTI (%d aturan perkiraan digantikan)"
                  % (len(fr), len(superseded)))
    else:
        res, err = _safe(fetch_fred_calendar_html, today.isoformat(), end.isoformat())
        if err:
            print("  ! FRED kalender publik: %s — CPI/PPI/PCE tetap PERKIRAAN" % err, file=sys.stderr)
        else:
            fr, superseded = res
            rows += fr
            print("  FRED     : %d tanggal rilis PASTI dari kalender publik (tanpa kunci; %d aturan perkiraan digantikan)"
                  % (len(fr), len(superseded)))

    y, m = today.year, today.month
    for _ in range(weeks // 4 + 3):
        for name, src, t_et, rule, cert in RECURRING:
            if name in superseded:
                continue  # FRED sudah memberi tanggal pasti untuk rilis ini
            d = resolve(rule, y, m)
            if d:
                rows.append({"date": d.isoformat(), "event": name, "source": src,
                             "time_et": t_et, "certainty": cert})
        m += 1
        if m > 12:
            m, y = 1, y + 1

    seen, uniq = set(), []
    for r in sorted(rows, key=lambda r: (r["date"], r["event"])):
        k = (r["date"], r["event"])
        if k not in seen:
            seen.add(k)
            uniq.append(r)
    return uniq


def main():
    ap = argparse.ArgumentParser(description="Kalender rilis ekonomi US")
    ap.add_argument("--weeks", type=int, default=2)
    a = ap.parse_args()

    rows = build(max(a.weeks, 1))

    # JANGAN turunkan baris `exact` jadi `estimated`.
    #
    # KEJADIAN NYATA 9-10 September 2026: run tanggal 9 punya FRED_API_KEY aktif
    # dan menulis "PPI 10 Sep / CPI 11 Sep" dengan certainty=exact. Run tanggal 10
    # jatuh ke mode estimasi (kunci tidak tersedia) dan MENIMPA keduanya dengan
    # tebakan "CPI 14 Sep / PPI 15 Sep" — dua hari meleset, di pekan CPI. Tanpa
    # penjagaan ini, kualitas kalender bisa MEMBURUK diam-diam antar run.
    #
    # Aturannya: untuk (event) yang sama, baris exact yang sudah tersimpan dan
    # belum lewat menang atas baris estimated yang baru.
    prev = {}
    if os.path.exists(OUT):
        try:
            with open(OUT) as f:
                for r in csv.DictReader(f):
                    if r.get("certainty") == "exact":
                        prev.setdefault(r["event"], []).append(r)
        except Exception:                                     # noqa: BLE001
            prev = {}
    today_iso = date.today().isoformat()
    kept = []
    for r in rows:
        if r.get("certainty") == "estimated":
            keep = [p for p in prev.get(r["event"], []) if p["date"] >= today_iso]
            if keep:
                continue                    # baris exact lama dipertahankan
        kept.append(r)
    for ev, ps in prev.items():
        for p in ps:
            if p["date"] >= today_iso and not any(
                    k["event"] == ev and k["date"] == p["date"] for k in kept):
                kept.append(p)
    rows = sorted(kept, key=lambda r: (r["date"], r.get("time_et", "")))

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["date", "time_et", "event", "source", "certainty"],
                           extrasaction="ignore")
        w.writeheader(); w.writerows(rows)

    today = date.today()
    end = today + timedelta(weeks=a.weeks)
    win = [r for r in rows if today.isoformat() <= r["date"] <= end.isoformat()]
    print("\n%d hari ke depan (%s → %s):\n" % ((end - today).days, today, end))
    mark = {"exact": "●", "computed": "◐", "estimated": "○"}
    cur = None
    for r in win:
        if r["date"] != cur:
            cur = r["date"]
            print("  %s %s" % (cur, datetime.strptime(cur, "%Y-%m-%d").strftime("%a")))
        print("    %s %-6s %-34s %s" % (mark.get(r["certainty"], "?"),
                                        r["time_et"] or "—", r["event"][:34], r["source"]))
    print("\n  ● pasti (sumber resmi)   ◐ dihitung dari aturan kalender   ○ perkiraan pola")
    print("  calendar_us.csv: %d baris total" % len(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
