#!/usr/bin/env python3
"""
econ — kolektor data ekonomi US untuk macrodesk.

Sumber (semua resmi, semua keyless kecuali FRED/BEA yang opsional):
  BLS API v1      CPI, core CPI, PPI, upah, pengangguran
  Federal Reserve H.15 selected interest rates (CSV), press & speeches RSS
  Yahoo           DXY (DX-Y.NYB)
  FRED            opsional — aktif kalau env FRED_API_KEY diisi (PCE, dll)

Mendeteksi RILIS BARU, bukan sekadar mengunduh: kalau periode terakhir suatu seri
berubah sejak run sebelumnya, itu dicatat ke data/econ/releases.log. Ini lebih andal
daripada menebak dari kalender — yang dicatat adalah data yang benar-benar terbit.
"""

import csv
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "macrodesk"))
from macro_inti import _get, _safe, fetch_quote, UA, TIMEOUT  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ECON = os.path.join(HERE, "data", "econ")

BLS_SERIES = {
    "CUUR0000SA0":     "CPI-U all items (NSA)",
    "CUSR0000SA0":     "CPI-U all items (SA)",
    "CUUR0000SA0L1E":  "CPI-U core, less food & energy (NSA)",
    "CUSR0000SA0L1E":  "CPI-U core, less food & energy (SA)",
    "WPUFD4":          "PPI final demand",
    "WPUFD49104":      "PPI final demand less food & energy",
    "LNS14000000":     "Unemployment rate",
    "CES0500000003":   "Average hourly earnings, total private",
    "CES0000000001":   "Total nonfarm payrolls (SA, thousands)",
}

FED_RSS = {
    "press_monetary": "https://www.federalreserve.gov/feeds/press_monetary.xml",
    "press_all":      "https://www.federalreserve.gov/feeds/press_all.xml",
    "speeches":       "https://www.federalreserve.gov/feeds/speeches.xml",
}

# H.15 constant-maturity Treasury, unduhan resmi Fed (bukan lewat FRED)
H15_URL = ("https://www.federalreserve.gov/datadownload/Output.aspx?rel=H15"
           "&series=bf17364827e38702b42a58cf8eaa3f78&lastobs=250&from=&to="
           "&filetype=csv&label=include&layout=seriescolumn")

# id: (nama, dimensi, jumlah observasi diambil)
# Jumlah observasi disetel per frekuensi: seri harian butuh ~260 untuk setahun,
# mingguan ~120, bulanan ~36. Satu limit seragam akan memotong seri harian
# jadi sebulan atau memboroskan payload untuk seri bulanan.
FRED_SERIES = {
    "PCEPI":        ("PCE price index",                     "inflasi",    36),
    "PCEPILFE":     ("PCE core price index",                "inflasi",    36),

    "T10YIE":       ("Breakeven 10 tahun",                  "ekspektasi", 260),
    "T5YIE":        ("Breakeven 5 tahun",                   "ekspektasi", 260),
    "T5YIFR":       ("5y5y forward inflation",              "ekspektasi", 260),
    "EXPINF10YR":   ("Cleveland Fed, ekspektasi 10th",      "ekspektasi", 36),
    "MICH":         ("U. Michigan, ekspektasi 1th",         "ekspektasi", 36),

    "T10Y2Y":       ("Spread 10Y-2Y",                       "kurva",      260),
    "T10Y3M":       ("Spread 10Y-3M",                       "kurva",      260),

    "RRPONTSYD":    ("Reverse repo overnight",              "likuiditas", 260),
    "WALCL":        ("Neraca Fed",                          "likuiditas", 120),

    "NFCI":         ("Chicago Fed, kondisi keuangan",       "kondisi",    120),
    "BAMLH0A0HYM2": ("High yield OAS spread",               "kredit",     260),

    "ICSA":         ("Klaim pengangguran awal",             "aktivitas",  120),
    "DTWEXBGS":     ("Dollar index, broad (Fed)",           "fx",         260),
}


def _post_json(url, payload):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


# ---------------------------------------------------------------- BLS

def fetch_bls(year=None):
    year = year or datetime.now().year
    d = _post_json("https://api.bls.gov/publicAPI/v1/timeseries/data/",
                   {"seriesid": list(BLS_SERIES),
                    "startyear": str(year - 1), "endyear": str(year)})
    if d.get("status") != "REQUEST_SUCCEEDED":
        raise RuntimeError("BLS: %s %s" % (d.get("status"), d.get("message")))
    out = {}
    for s in d.get("Results", {}).get("series", []):
        rows = []
        for x in s.get("data", []):
            if not x.get("period", "").startswith("M"):
                continue  # lewati agregat tahunan (M13)
            try:
                rows.append({
                    "period": "%s-%02d" % (x["year"], int(x["period"][1:])),
                    "period_name": x["periodName"],
                    "value": float(x["value"]),
                })
            except (ValueError, KeyError):
                pass
        rows.sort(key=lambda r: r["period"])
        out[s["seriesID"]] = rows
    return out


# ---------------------------------------------------------------- Fed

def fetch_h15():
    """Selected Interest Rates (H.15), langsung dari Fed."""
    text = _get(H15_URL)
    lines = [l for l in text.splitlines() if l.strip()]
    hdr_i = next(i for i, l in enumerate(lines) if l.startswith('"Time Period"'))
    cols = next(csv.reader([lines[hdr_i]]))
    rows = []
    for line in lines[hdr_i + 1:]:
        v = next(csv.reader([line]))
        if not v or not re.match(r"^\d{4}-\d{2}-\d{2}$", v[0]):
            continue
        rec = {"date": v[0]}
        for c, x in zip(cols[1:], v[1:]):
            if x not in ("", "ND", "NA"):
                try:
                    rec[c] = float(x)
                except ValueError:
                    pass
        # Hari libur pasar tetap diterbitkan Fed sebagai baris "ND" di semua kolom.
        # Menyimpannya membuat "H.15 terakhir" tampak lebih maju daripada data yang
        # sebenarnya ada — dan itu justru angka yang dipakai membandingkan lag.
        if len(rec) > 1:
            rows.append(rec)
    rows.sort(key=lambda r: r["date"])
    return cols, rows


def fetch_fed_rss():
    items = []
    for name, url in FED_RSS.items():
        try:
            t = _get(url)
        except Exception as e:  # noqa: BLE001
            print("  ! RSS %s: %s" % (name, e), file=sys.stderr)
            continue
        for block in re.findall(r"<item>(.*?)</item>", t, re.S):
            def g(k, b=block):
                m = re.search(r"<%s>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</%s>" % (k, k), b, re.S)
                return (m.group(1).strip() if m else "")
            title = re.sub(r"&#39;", "'", g("title"))
            title = re.sub(r"&amp;", "&", re.sub(r"<[^>]+>", "", title))
            items.append({"feed": name, "pub_date": g("pubDate"),
                          "title": title, "link": g("link")})
    return items


# ---------------------------------------------------------------- FRED (opsional)

FRED_PERCOBAAN = 3   # total percobaan per seri
FRED_JEDA = 2        # detik sebelum ulangan pertama, digandakan tiap ulangan


def _get_fred(url, sid):
    """GET ke FRED dengan ulangan singkat untuk error 5xx.

    502/503 dari FRED hampir selalu sementara dan lewat dalam hitungan detik.
    Error 4xx (kunci salah, seri tidak ada) TIDAK diulang — jawabannya tidak akan
    berubah, jadi mengulangnya hanya menunda run tanpa menambah peluang berhasil.
    """
    jeda = FRED_JEDA
    for percobaan in range(1, FRED_PERCOBAAN + 1):
        try:
            return _get(url)
        except urllib.error.HTTPError as e:
            if e.code < 500 or percobaan == FRED_PERCOBAAN:
                raise
            print("  . FRED %s: HTTP %d, ulang dalam %d dtk (percobaan %d/%d)"
                  % (sid, e.code, jeda, percobaan, FRED_PERCOBAAN), file=sys.stderr)
            time.sleep(jeda)
            jeda *= 2


def fetch_fred(key):
    """Tarik semua seri FRED. Kembalikan (data, daftar_seri_gagal).

    Kegagalan DIKEMBALIKAN, bukan ditelan diam-diam: pemanggil perlu tahu seri
    mana yang kosong supaya bisa mempertahankan baris lamanya di fred.csv.
    """
    out, gagal = {}, []
    for sid, (_name, _dim, n) in FRED_SERIES.items():
        try:
            d = json.loads(_get_fred(
                "https://api.stlouisfed.org/fred/series/observations"
                "?series_id=%s&api_key=%s&file_type=json&sort_order=desc&limit=%d"
                % (sid, key, n), sid))
            obs = [{"date": o["date"], "value": float(o["value"])}
                   for o in d.get("observations", []) if o.get("value") not in (".", "", None)]
            obs.sort(key=lambda o: o["date"])
            # Balasan 200 tapi kosong tetap kegagalan: menuliskannya akan menghapus
            # seri dari arsip persis seperti error jaringan.
            if not obs:
                raise RuntimeError("balasan tanpa observasi terpakai")
            out[sid] = obs
        except Exception as e:  # noqa: BLE001
            print("  ! FRED %s: %s" % (sid, e), file=sys.stderr)
            gagal.append(sid)
    return out, gagal


# ---------------------------------------------------------------- tulis + deteksi rilis

def _state_path():
    return os.path.join(ECON, "_state.json")


def load_state():
    try:
        return json.load(open(_state_path()))
    except Exception:  # noqa: BLE001
        return {}


def save_state(st):
    json.dump(st, open(_state_path(), "w"), indent=2)


def log_release(msg):
    with open(os.path.join(ECON, "releases.log"), "a") as f:
        f.write("%s  %s\n" % (datetime.now(timezone.utc).isoformat(timespec="seconds"), msg))


def read_fred_csv(path):
    """Baca fred.csv yang ada -> {series_id: [{date, value}, ...]} terurut naik.

    Jaring pengaman untuk seri yang gagal ditarik. Nilai sengaja dibiarkan sebagai
    STRING apa adanya, bukan di-float-kan, supaya baris yang dipertahankan ditulis
    ulang persis seperti aslinya tanpa perubahan pembulatan.
    """
    out = {}
    try:
        with open(path, newline="") as f:
            for r in csv.DictReader(f):
                sid = (r.get("series_id") or "").strip()
                d = (r.get("date") or "").strip()
                if sid and d:
                    out.setdefault(sid, []).append({"date": d, "value": r.get("value", "")})
    except Exception:  # noqa: BLE001 - belum ada file / file rusak = tidak ada cadangan
        return {}
    for obs in out.values():
        obs.sort(key=lambda o: o["date"])
    return out


def write_csv(path, rows, cols):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main():
    os.makedirs(ECON, exist_ok=True)
    state = load_state()
    new_state = dict(state)
    fresh = []

    # --- BLS
    bls, err = _safe(fetch_bls)
    if err:
        print("  ! BLS: %s" % err, file=sys.stderr)
    elif bls:
        rows = []
        for sid, series in bls.items():
            for r in series:
                rows.append({"series_id": sid, "series_name": BLS_SERIES.get(sid, ""),
                             "period": r["period"], "value": r["value"]})
            if series:
                last = series[-1]["period"]
                key = "bls:" + sid
                if state.get(key) and state[key] != last:
                    msg = "RILIS BARU  %s (%s): periode %s -> %s, nilai %s" % (
                        BLS_SERIES.get(sid, sid), sid, state[key], last, series[-1]["value"])
                    fresh.append(msg); log_release(msg)
                new_state[key] = last
        write_csv(os.path.join(ECON, "bls.csv"), rows,
                  ["series_id", "series_name", "period", "value"])
        print("  BLS      : %d seri, %d observasi" % (len(bls), len(rows)))

    # --- H.15
    h15, err = _safe(fetch_h15)
    if err:
        print("  ! H.15: %s" % err, file=sys.stderr)
    elif h15:
        cols, rows = h15
        write_csv(os.path.join(ECON, "h15_selected_rates.csv"), rows,
                  ["date"] + [c for c in cols[1:]])
        last = rows[-1]["date"]
        if state.get("h15") and state["h15"] != last:
            msg = "H.15 terbaru: %s (sebelumnya %s)" % (last, state["h15"])
            fresh.append(msg); log_release(msg)
        new_state["h15"] = last
        print("  H.15     : %d hari, terakhir %s" % (len(rows), last))

    # --- RSS Fed
    rss, err = _safe(fetch_fed_rss)
    if err:
        print("  ! RSS: %s" % err, file=sys.stderr)
    elif rss:
        write_csv(os.path.join(ECON, "fed_news.csv"), rss,
                  ["feed", "pub_date", "title", "link"])
        seen = set(state.get("fed_links", []))
        new_items = [i for i in rss if i["link"] and i["link"] not in seen]
        for i in new_items[:10]:
            low = i["title"].lower()
            tag = ("FOMC" if "fomc" in low else
                   "JACKSON HOLE" if "jackson hole" in low else
                   "PIDATO" if i["feed"] == "speeches" else "FED")
            msg = "%s: %s" % (tag, i["title"][:110])
            fresh.append(msg); log_release(msg)
        new_state["fed_links"] = [i["link"] for i in rss][:200]
        print("  Fed RSS  : %d item, %d baru" % (len(rss), len(new_items)))

    # --- DXY
    dxy, err = _safe(fetch_quote, "DX-Y.NYB", True)
    if err:
        print("  ! DXY: %s" % err, file=sys.stderr)
    elif dxy and dxy.get("series"):
        write_csv(os.path.join(ECON, "dxy.csv"),
                  [{"date": d, "close": c} for d, c in dxy["series"]], ["date", "close"])
        print("  DXY      : %.3f (%d hari riwayat)" % (dxy["last"], len(dxy["series"])))

    # --- FRED opsional
    key = os.environ.get("FRED_API_KEY", "").strip()
    if key:
        fred_path = os.path.join(ECON, "fred.csv")
        fred, gagal = fetch_fred(key)

        # Seri yang gagal ditarik TIDAK boleh lenyap dari arsip. fred.csv ditulis
        # ulang penuh tiap run, jadi sebelum menulis kita baca isinya dan
        # mempertahankan baris seri yang gagal.
        #
        # Terbukti 2026-09-17: satu "HTTP Error 502: Bad Gateway" pada EXPINF10YR
        # menghapus SELURUH riwayat seri itu dari fred.csv, dan konsumen hilir ikut
        # kehilangannya tanpa pemberitahuan — sheet "Data Bulanan" recapdesk turun
        # dari 12 ke 11 baris. Data lama yang DITANDAI BASI jauh lebih baik daripada
        # seri yang hilang diam-diam. Prinsipnya sama dengan penjagaan kalender:
        # kegagalan API tidak boleh memperburuk arsip.
        lama = read_fred_csv(fred_path) if gagal else {}
        basi = {}
        for sid in gagal:
            obs_lama = lama.get(sid)
            if obs_lama:
                basi[sid] = obs_lama
                msg = ("DATA LAMA  %s (%s): gagal ditarik, memakai isi fred.csv "
                       "sebelumnya — observasi terakhir %s, %d observasi. BASI, "
                       "bukan data segar." % (FRED_SERIES[sid][0], sid,
                                              obs_lama[-1]["date"], len(obs_lama)))
            else:
                msg = ("DATA HILANG  %s (%s): gagal ditarik dan tidak ada baris lama "
                       "di fred.csv — seri ini absen dari arsip." % (
                           FRED_SERIES[sid][0], sid))
            print("  ! " + msg, file=sys.stderr)
            log_release(msg)  # macrodesk.log dirotasi di 2 MB; releases.log permanen

        rows = []
        for sid, (name, dim, _n) in FRED_SERIES.items():
            obs = fred.get(sid) or basi.get(sid)
            if not obs:
                continue
            for o in obs:
                rows.append({"series_id": sid, "series_name": name, "dimension": dim,
                             "date": o["date"], "value": o["value"]})
            # Deteksi rilis hanya untuk seri yang benar-benar baru ditarik. Seri basi
            # tidak boleh menyentuh state: tanggalnya berasal dari run sebelumnya,
            # dan menuliskannya kembali akan melaporkan ulang rilis lama sebagai baru
            # begitu seri itu pulih.
            if sid in fred:
                last = obs[-1]["date"]
                k = "fred:" + sid
                if state.get(k) and state[k] != last:
                    msg = "RILIS BARU  %s (%s): %s -> %s, nilai %s" % (
                        name, sid, state[k], last, obs[-1]["value"])
                    fresh.append(msg); log_release(msg)
                new_state[k] = last
        if rows:
            write_csv(fred_path, rows,
                      ["series_id", "series_name", "dimension", "date", "value"])
            dims = {}
            for sid, (_n, dim, _c) in FRED_SERIES.items():
                if sid in fred or sid in basi:
                    dims[dim] = dims.get(dim, 0) + 1
            print("  FRED     : %d seri, %d observasi  (%s)%s" % (
                len(fred) + len(basi), len(rows),
                ", ".join("%s %d" % (d, c) for d, c in sorted(dims.items())),
                "   [%d seri DATA LAMA: %s]" % (len(basi), ", ".join(sorted(basi)))
                if basi else ""))
    else:
        print("  FRED     : dilewati (FRED_API_KEY belum diset)")

    save_state(new_state)
    if fresh:
        print("\n  *** %d PERUBAHAN BARU ***" % len(fresh))
        for m in fresh[:12]:
            print("   -", m)
    return 0


if __name__ == "__main__":
    sys.exit(main())
