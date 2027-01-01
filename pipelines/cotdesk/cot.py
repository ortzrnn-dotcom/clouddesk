#!/usr/bin/env python3
"""
cotdesk — CFTC Commitments of Traders untuk emas dan mata uang, format long.

Default: GOLD (COMEX, 088691) + delapan mata uang (EUR, GBP, JPY, AUD, NZD,
CHF, CAD di CME dan indeks USD di ICE), laporan **Futures-and-Options Combined**:

  * legacy_combined  (jun7-fc8e) -> Non-commercial / Commercial / Non-reportable
  * disagg_combined  (kh3c-gbw2) -> Producer-Merchant / Swap / Managed Money / Other
                                    (komoditas saja: emas dan logam)
  * tff_combined     (yw9f-hn96) -> Dealer / Asset Manager / Leveraged Funds / Other
                                    (Traders in Financial Futures: mata uang)

Keluaran utama `data/cot_long.csv` berformat long (tidy):

    report_date, contract, contract_code, report, metric, value, unit

Seluruh riwayat dibangun ulang dari API tiap kali ada rilis baru, jadi file ini
menyembuhkan diri sendiri — Mac mati sebulan pun tidak meninggalkan lubang.

Stdlib-only. Jalan di Python 3.9 bawaan macOS.
"""

import argparse
import csv
import json
import os
import sys
import urllib.request
import urllib.parse
from datetime import date as Tanggal, datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(HERE, "data")
EXPORT_DIR = os.path.join(HERE, "export")
LONG_CSV = os.path.join(DATA_DIR, "cot_long.csv")

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 cotdesk/1.0"
TIMEOUT = 40
PAGE = 5000

BASE = "https://publicreporting.cftc.gov/resource/{ds}.json?{q}"
DATE_COL = "report_date_as_yyyy_mm_dd"
CODE_COL = "cftc_contract_market_code"

LONG_FIELDS = ["report_date", "contract", "contract_code", "report", "metric", "value", "unit"]

# ---------------------------------------------------------------- kontrak

# (kode pasar CFTC, label)
CONTRACTS = {
    "gold":         ("088691", "GOLD - COMEX"),
    "micro_gold":   ("088695", "MICRO GOLD - COMEX"),
    "silver":       ("084691", "SILVER - COMEX"),
    "micro_silver": ("084694", "MICRO SILVER - COMEX"),
    "copper":       ("085692", "COPPER #1 - COMEX"),
    "platinum":     ("076651", "PLATINUM - NYMEX"),
    "palladium":    ("075651", "PALLADIUM - NYMEX"),
    # mata uang: harga futures = mata uang itu dalam USD, kecuali indeks USD
    "eur":          ("099741", "EURO FX - CME"),
    "gbp":          ("096742", "BRITISH POUND - CME"),
    "jpy":          ("097741", "JAPANESE YEN - CME"),
    "aud":          ("232741", "AUSTRALIAN DOLLAR - CME"),
    "nzd":          ("112741", "NZ DOLLAR - CME"),
    "chf":          ("092741", "SWISS FRANC - CME"),
    "cad":          ("090741", "CANADIAN DOLLAR - CME"),
    "usd":          ("098662", "USD INDEX - ICE"),
}
FX = ["eur", "gbp", "jpy", "aud", "nzd", "chf", "cad", "usd"]
DEFAULT_CONTRACTS = ["gold"] + FX

# Laporan yang berlaku per kelompok. Disaggregated hanya untuk komoditas; mata
# uang memakai TFF. Futures-only mata uang tidak disimpan: opsi FX di CME kecil
# dan menggandakan ukuran cache tanpa banyak informasi.
REPORTS_FX = ["legacy_combined", "tff_combined"]


def berlaku(contract, report):
    if contract in FX:
        return report in REPORTS_FX
    return not report.startswith("tff_")

# ---------------------------------------------------------------- skema

# Nama kolom CFTC itu tidak konsisten dan mengandung typo yang sudah permanen
# di API: `noncomm_postions_spread_all` (positions), `change_in_noncomm_spead_all`
# (spread), dan `swap__positions_short_all` (dobel underscore). Peta ini ada
# supaya typo itu berhenti di sini dan tidak menular ke file data.
#
# Hanya kolom "_all" yang diambil. Untuk logam tidak ada crop year, sehingga
# kolom `_old` selalu menduplikasi `_all` dan `_other` selalu nol — memuatnya
# hanya menggandakan ukuran file tanpa menambah informasi.

LEGACY_MAP = [
    ("open_interest_all",            "oi",                   "contracts"),
    ("noncomm_positions_long_all",   "noncomm_long",         "contracts"),
    ("noncomm_positions_short_all",  "noncomm_short",        "contracts"),
    ("noncomm_postions_spread_all",  "noncomm_spread",       "contracts"),
    ("comm_positions_long_all",      "comm_long",            "contracts"),
    ("comm_positions_short_all",     "comm_short",           "contracts"),
    ("tot_rept_positions_long_all",  "rept_long",            "contracts"),
    ("tot_rept_positions_short",     "rept_short",           "contracts"),
    ("nonrept_positions_long_all",   "nonrept_long",         "contracts"),
    ("nonrept_positions_short_all",  "nonrept_short",        "contracts"),
    ("change_in_open_interest_all",  "chg_oi",               "contracts"),
    ("change_in_noncomm_long_all",   "chg_noncomm_long",     "contracts"),
    ("change_in_noncomm_short_all",  "chg_noncomm_short",    "contracts"),
    ("change_in_noncomm_spead_all",  "chg_noncomm_spread",   "contracts"),
    ("change_in_comm_long_all",      "chg_comm_long",        "contracts"),
    ("change_in_comm_short_all",     "chg_comm_short",       "contracts"),
    ("change_in_tot_rept_long_all",  "chg_rept_long",        "contracts"),
    ("change_in_tot_rept_short",     "chg_rept_short",       "contracts"),
    ("change_in_nonrept_long_all",   "chg_nonrept_long",     "contracts"),
    ("change_in_nonrept_short_all",  "chg_nonrept_short",    "contracts"),
    ("pct_of_oi_noncomm_long_all",   "pct_oi_noncomm_long",  "pct"),
    ("pct_of_oi_noncomm_short_all",  "pct_oi_noncomm_short", "pct"),
    ("pct_of_oi_noncomm_spread",     "pct_oi_noncomm_spread","pct"),
    ("pct_of_oi_comm_long_all",      "pct_oi_comm_long",     "pct"),
    ("pct_of_oi_comm_short_all",     "pct_oi_comm_short",    "pct"),
    ("pct_of_oi_tot_rept_long_all",  "pct_oi_rept_long",     "pct"),
    ("pct_of_oi_tot_rept_short",     "pct_oi_rept_short",    "pct"),
    ("pct_of_oi_nonrept_long_all",   "pct_oi_nonrept_long",  "pct"),
    ("pct_of_oi_nonrept_short_all",  "pct_oi_nonrept_short", "pct"),
    ("traders_tot_all",              "traders_total",        "traders"),
    ("traders_noncomm_long_all",     "traders_noncomm_long", "traders"),
    ("traders_noncomm_short_all",    "traders_noncomm_short","traders"),
    ("traders_noncomm_spread_all",   "traders_noncomm_spread","traders"),
    ("traders_comm_long_all",        "traders_comm_long",    "traders"),
    ("traders_comm_short_all",       "traders_comm_short",   "traders"),
    ("traders_tot_rept_long_all",    "traders_rept_long",    "traders"),
    ("traders_tot_rept_short_all",   "traders_rept_short",   "traders"),
    ("conc_gross_le_4_tdr_long",     "conc_gross_4_long",    "pct"),
    ("conc_gross_le_4_tdr_short",    "conc_gross_4_short",   "pct"),
    ("conc_gross_le_8_tdr_long",     "conc_gross_8_long",    "pct"),
    ("conc_gross_le_8_tdr_short",    "conc_gross_8_short",   "pct"),
    ("conc_net_le_4_tdr_long_all",   "conc_net_4_long",      "pct"),
    ("conc_net_le_4_tdr_short_all",  "conc_net_4_short",     "pct"),
    ("conc_net_le_8_tdr_long_all",   "conc_net_8_long",      "pct"),
    ("conc_net_le_8_tdr_short_all",  "conc_net_8_short",     "pct"),
]

DISAGG_MAP = [
    ("open_interest_all",             "oi",                    "contracts"),
    ("prod_merc_positions_long",      "prod_long",             "contracts"),
    ("prod_merc_positions_short",     "prod_short",            "contracts"),
    ("swap_positions_long_all",       "swap_long",             "contracts"),
    ("swap__positions_short_all",     "swap_short",            "contracts"),
    ("swap__positions_spread_all",    "swap_spread",           "contracts"),
    ("m_money_positions_long_all",    "mm_long",               "contracts"),
    ("m_money_positions_short_all",   "mm_short",              "contracts"),
    ("m_money_positions_spread",      "mm_spread",             "contracts"),
    ("other_rept_positions_long",     "other_long",            "contracts"),
    ("other_rept_positions_short",    "other_short",           "contracts"),
    ("other_rept_positions_spread",   "other_spread",          "contracts"),
    ("tot_rept_positions_long_all",   "rept_long",             "contracts"),
    ("tot_rept_positions_short",      "rept_short",            "contracts"),
    ("nonrept_positions_long_all",    "nonrept_long",          "contracts"),
    ("nonrept_positions_short_all",   "nonrept_short",         "contracts"),
    ("change_in_open_interest_all",   "chg_oi",                "contracts"),
    ("change_in_prod_merc_long",      "chg_prod_long",         "contracts"),
    ("change_in_prod_merc_short",     "chg_prod_short",        "contracts"),
    ("change_in_swap_long_all",       "chg_swap_long",         "contracts"),
    ("change_in_swap_short_all",      "chg_swap_short",        "contracts"),
    ("change_in_swap_spread_all",     "chg_swap_spread",       "contracts"),
    ("change_in_m_money_long_all",    "chg_mm_long",           "contracts"),
    ("change_in_m_money_short_all",   "chg_mm_short",          "contracts"),
    ("change_in_m_money_spread",      "chg_mm_spread",         "contracts"),
    ("change_in_other_rept_long",     "chg_other_long",        "contracts"),
    ("change_in_other_rept_short",    "chg_other_short",       "contracts"),
    ("change_in_other_rept_spread",   "chg_other_spread",      "contracts"),
    ("change_in_tot_rept_long_all",   "chg_rept_long",         "contracts"),
    ("change_in_tot_rept_short",      "chg_rept_short",        "contracts"),
    ("change_in_nonrept_long_all",    "chg_nonrept_long",      "contracts"),
    ("change_in_nonrept_short_all",   "chg_nonrept_short",     "contracts"),
    ("pct_of_oi_prod_merc_long",      "pct_oi_prod_long",      "pct"),
    ("pct_of_oi_prod_merc_short",     "pct_oi_prod_short",     "pct"),
    ("pct_of_oi_swap_long_all",       "pct_oi_swap_long",      "pct"),
    ("pct_of_oi_swap_short_all",      "pct_oi_swap_short",     "pct"),
    ("pct_of_oi_swap_spread_all",     "pct_oi_swap_spread",    "pct"),
    ("pct_of_oi_m_money_long_all",    "pct_oi_mm_long",        "pct"),
    ("pct_of_oi_m_money_short_all",   "pct_oi_mm_short",       "pct"),
    ("pct_of_oi_m_money_spread",      "pct_oi_mm_spread",      "pct"),
    ("pct_of_oi_other_rept_long",     "pct_oi_other_long",     "pct"),
    ("pct_of_oi_other_rept_short",    "pct_oi_other_short",    "pct"),
    ("pct_of_oi_other_rept_spread",   "pct_oi_other_spread",   "pct"),
    ("pct_of_oi_tot_rept_long_all",   "pct_oi_rept_long",      "pct"),
    ("pct_of_oi_tot_rept_short",      "pct_oi_rept_short",     "pct"),
    ("pct_of_oi_nonrept_long_all",    "pct_oi_nonrept_long",   "pct"),
    ("pct_of_oi_nonrept_short_all",   "pct_oi_nonrept_short",  "pct"),
    ("traders_tot_all",               "traders_total",         "traders"),
    ("traders_prod_merc_long_all",    "traders_prod_long",     "traders"),
    ("traders_prod_merc_short_all",   "traders_prod_short",    "traders"),
    ("traders_swap_long_all",         "traders_swap_long",     "traders"),
    ("traders_swap_short_all",        "traders_swap_short",    "traders"),
    ("traders_swap_spread_all",       "traders_swap_spread",   "traders"),
    ("traders_m_money_long_all",      "traders_mm_long",       "traders"),
    ("traders_m_money_short_all",     "traders_mm_short",      "traders"),
    ("traders_m_money_spread_all",    "traders_mm_spread",     "traders"),
    ("traders_other_rept_long_all",   "traders_other_long",    "traders"),
    ("traders_other_rept_short",      "traders_other_short",   "traders"),
    ("traders_other_rept_spread",     "traders_other_spread",  "traders"),
    ("traders_tot_rept_long_all",     "traders_rept_long",     "traders"),
    ("traders_tot_rept_short_all",    "traders_rept_short",    "traders"),
    ("conc_gross_le_4_tdr_long",      "conc_gross_4_long",     "pct"),
    ("conc_gross_le_4_tdr_short",     "conc_gross_4_short",    "pct"),
    ("conc_gross_le_8_tdr_long",      "conc_gross_8_long",     "pct"),
    ("conc_gross_le_8_tdr_short",     "conc_gross_8_short",    "pct"),
    ("conc_net_le_4_tdr_long_all",    "conc_net_4_long",       "pct"),
    ("conc_net_le_4_tdr_short_all",   "conc_net_4_short",      "pct"),
    ("conc_net_le_8_tdr_long_all",    "conc_net_8_long",       "pct"),
    ("conc_net_le_8_tdr_short_all",   "conc_net_8_short",      "pct"),
]

TFF_MAP = [
    ("open_interest_all",             "oi",                    "contracts"),
    ("dealer_positions_long_all",     "dealer_long",           "contracts"),
    ("dealer_positions_short_all",    "dealer_short",          "contracts"),
    ("dealer_positions_spread_all",   "dealer_spread",         "contracts"),
    ("asset_mgr_positions_long",      "am_long",               "contracts"),
    ("asset_mgr_positions_short",     "am_short",              "contracts"),
    ("asset_mgr_positions_spread",    "am_spread",             "contracts"),
    ("lev_money_positions_long",      "lev_long",              "contracts"),
    ("lev_money_positions_short",     "lev_short",             "contracts"),
    ("lev_money_positions_spread",    "lev_spread",            "contracts"),
    ("other_rept_positions_long",     "other_long",            "contracts"),
    ("other_rept_positions_short",    "other_short",           "contracts"),
    ("other_rept_positions_spread",   "other_spread",          "contracts"),
    ("tot_rept_positions_long_all",   "rept_long",             "contracts"),
    ("tot_rept_positions_short",      "rept_short",            "contracts"),
    ("nonrept_positions_long_all",    "nonrept_long",          "contracts"),
    ("nonrept_positions_short_all",   "nonrept_short",         "contracts"),
    ("change_in_open_interest_all",   "chg_oi",                "contracts"),
    ("change_in_dealer_long_all",     "chg_dealer_long",       "contracts"),
    ("change_in_dealer_short_all",    "chg_dealer_short",      "contracts"),
    ("change_in_asset_mgr_long",      "chg_am_long",           "contracts"),
    ("change_in_asset_mgr_short",     "chg_am_short",          "contracts"),
    ("change_in_lev_money_long",      "chg_lev_long",          "contracts"),
    ("change_in_lev_money_short",     "chg_lev_short",         "contracts"),
    ("change_in_other_rept_long",     "chg_other_long",        "contracts"),
    ("change_in_other_rept_short",    "chg_other_short",       "contracts"),
    ("change_in_tot_rept_long_all",   "chg_rept_long",         "contracts"),
    ("change_in_tot_rept_short",      "chg_rept_short",        "contracts"),
    ("change_in_nonrept_long_all",    "chg_nonrept_long",      "contracts"),
    ("change_in_nonrept_short_all",   "chg_nonrept_short",     "contracts"),
    ("traders_tot_all",               "traders_total",         "traders"),
    ("traders_dealer_long_all",       "traders_dealer_long",   "traders"),
    ("traders_dealer_short_all",      "traders_dealer_short",  "traders"),
    ("traders_asset_mgr_long_all",    "traders_am_long",       "traders"),
    ("traders_asset_mgr_short_all",   "traders_am_short",      "traders"),
    ("traders_lev_money_long_all",    "traders_lev_long",      "traders"),
    ("traders_lev_money_short_all",   "traders_lev_short",     "traders"),
    ("conc_net_le_4_tdr_long_all",    "conc_net_4_long",       "pct"),
    ("conc_net_le_4_tdr_short_all",   "conc_net_4_short",      "pct"),
]

TFF_NETS = [("lev_net",     "lev_long",     "lev_short"),
            ("am_net",      "am_long",      "am_short"),
            ("dealer_net",  "dealer_long",  "dealer_short"),
            ("other_net",   "other_long",   "other_short"),
            ("rept_net",    "rept_long",    "rept_short"),
            ("nonrept_net", "nonrept_long", "nonrept_short")]

# report -> (dataset id, peta kolom, pasangan net turunan, metrik untuk COT index)
REPORTS = {
    "legacy_combined": ("jun7-fc8e", LEGACY_MAP,
                        [("noncomm_net", "noncomm_long", "noncomm_short"),
                         ("comm_net",    "comm_long",    "comm_short"),
                         ("rept_net",    "rept_long",    "rept_short"),
                         ("nonrept_net", "nonrept_long", "nonrept_short")],
                        "noncomm_net"),
    "disagg_combined": ("kh3c-gbw2", DISAGG_MAP,
                        [("prod_net",    "prod_long",    "prod_short"),
                         ("swap_net",    "swap_long",    "swap_short"),
                         ("mm_net",      "mm_long",      "mm_short"),
                         ("other_net",   "other_long",   "other_short"),
                         ("rept_net",    "rept_long",    "rept_short"),
                         ("nonrept_net", "nonrept_long", "nonrept_short")],
                        "mm_net"),
    "legacy_futonly": ("6dca-aqww", LEGACY_MAP,
                       [("noncomm_net", "noncomm_long", "noncomm_short"),
                        ("comm_net",    "comm_long",    "comm_short"),
                        ("rept_net",    "rept_long",    "rept_short"),
                        ("nonrept_net", "nonrept_long", "nonrept_short")],
                       "noncomm_net"),
    "disagg_futonly": ("72hh-3qpy", DISAGG_MAP,
                       [("prod_net",    "prod_long",    "prod_short"),
                        ("swap_net",    "swap_long",    "swap_short"),
                        ("mm_net",      "mm_long",      "mm_short"),
                        ("other_net",   "other_long",   "other_short"),
                        ("rept_net",    "rept_long",    "rept_short"),
                        ("nonrept_net", "nonrept_long", "nonrept_short")],
                       "mm_net"),
    "tff_combined":   ("yw9f-hn96", TFF_MAP, TFF_NETS, "lev_net"),
}
# Permintaannya "option & futures" -> yang Combined. Futures-only ikut disimpan
# sejak 2026-08-30 karena selisih combined - futonly ADALAH eksposur opsi, dan
# itu tidak bisa direkonstruksi belakangan dari file combined saja. Contoh yang
# memaksa perubahan ini: minggu 25 Agu 2026, OI combined +83.175 sementara
# futures-only cuma +21.697 -> 74% kenaikan ada di opsi. Kalau hanya combined
# yang disimpan, fakta itu tidak terlihat sama sekali.
DEFAULT_REPORTS = ["legacy_combined", "disagg_combined",
                   "legacy_futonly", "disagg_futonly", "tff_combined"]

# Jendela COT index dalam minggu kalender, BUKAN jumlah laporan: sejak Desember
# 2026 CFTC terbit dua kali sepekan, jadi 52 laporan tidak lagi berarti setahun.
# Untuk riwayat mingguan hasilnya sama dengan hitungan 52/156 laporan yang lama.
INDEX_WINDOWS = [("1y", 52), ("3y", 156)]
# Riwayat minimal sebelum index dihitung: 51 minggu (toleransi 3 hari libur).
MIN_RIWAYAT_HARI = 51 * 7 - 3


# ---------------------------------------------------------------- util

def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def _q(**kw):
    return urllib.parse.urlencode({"$" + k: v for k, v in kw.items()})


def _num(v):
    if v in ("", None, "."):
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _fmt(v):
    """Tulis bilangan bulat tanpa ekor .0 — mayoritas nilai COT adalah kontrak."""
    if v is None:
        return ""
    if abs(v - round(v)) < 1e-9:
        return str(int(round(v)))
    return ("%.4f" % v).rstrip("0").rstrip(".")


# ---------------------------------------------------------------- fetch

def latest_report_date(dataset, code):
    """Satu baris saja — pengecekan kesegaran yang murah sebelum tarik penuh."""
    url = BASE.format(ds=dataset, q=_q(select=DATE_COL, limit=1,
                                       where="%s='%s'" % (CODE_COL, code),
                                       order=DATE_COL + " DESC"))
    rows = _get(url)
    return rows[0][DATE_COL][:10] if rows else None


def fetch_series(dataset, code, since=None, cols=None):
    """Seluruh riwayat satu kontrak, urut kronologis, dengan paging.

    `cols` membatasi kolom yang diminta ($select): baris legacy punya ±190 kolom
    (old/other/crop year) yang tidak dipakai, jadi unduhan menyusut lebih dari separuh.
    """
    where = "%s='%s'" % (CODE_COL, code)
    extra = {"select": ",".join([DATE_COL] + list(cols))} if cols else {}
    if since:
        where += " AND %s>='%sT00:00:00.000'" % (DATE_COL, since)
    out, offset = [], 0
    while True:
        url = BASE.format(ds=dataset, q=_q(where=where, limit=PAGE, offset=offset,
                                           order=DATE_COL + " ASC", **extra))
        page = _get(url)
        out.extend(page)
        if len(page) < PAGE:
            return out
        offset += PAGE


# ---------------------------------------------------------------- transform

def to_long(rows, contract, code, report):
    """Baris API lebar -> baris long, plus net turunan dan COT index."""
    dataset, cmap, nets, index_on = REPORTS[report]
    recs, wide = [], []

    for r in rows:
        date = r.get(DATE_COL, "")[:10]
        if not date:
            continue
        vals = {}
        for src, metric, unit in cmap:
            v = _num(r.get(src))
            if v is not None:
                vals[metric] = (v, unit)

        for name, lo, sh in nets:
            if lo in vals and sh in vals:
                vals[name] = (vals[lo][0] - vals[sh][0], "contracts")

        oi = vals.get("oi", (None,))[0]
        if oi:
            for name, _lo, _sh in nets:
                if name in vals:
                    vals["pct_oi_" + name] = (vals[name][0] / oi * 100.0, "pct")

        wide.append((date, vals))

    # COT index (Williams): posisi net dinormalisasi ke rentang min-maks jendela
    # berjalan. 0 = paling short dalam jendela, 100 = paling long. Dihitung di
    # sini, bukan di hilir, supaya definisinya cuma ada satu.
    wide.sort(key=lambda t: t[0])
    hist = [v.get(index_on, (None,))[0] for _d, v in wide]
    hari = [Tanggal.fromisoformat(d).toordinal() for d, _v in wide]
    awal = next((h for h, x in zip(hari, hist) if x is not None), None)
    kiri = {label: 0 for label, _w in INDEX_WINDOWS}
    for i, (date, vals) in enumerate(wide):
        for label, win in INDEX_WINDOWS:
            while hari[kiri[label]] <= hari[i] - win * 7:
                kiri[label] += 1
            if hist[i] is None or hari[i] - awal < MIN_RIWAYAT_HARI:
                continue
            w = [x for x in hist[kiri[label]:i + 1] if x is not None]
            span = max(w) - min(w)
            if span <= 0:
                continue
            vals["%s_index_%s" % (index_on, label)] = (
                (hist[i] - min(w)) / span * 100.0, "index")

    for date, vals in wide:
        for metric, (v, unit) in vals.items():
            recs.append({"report_date": date, "contract": contract,
                         "contract_code": code, "report": report,
                         "metric": metric, "value": _fmt(v), "unit": unit})
    return recs


# ---------------------------------------------------------------- store

def read_long():
    if not os.path.exists(LONG_CSV):
        return []
    with open(LONG_CSV) as f:
        return list(csv.DictReader(f))


def write_long(rows):
    os.makedirs(DATA_DIR, exist_ok=True)
    tmp = LONG_CSV + ".tmp"
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=LONG_FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, LONG_CSV)


def sort_key(r):
    return (r["contract"], r["report"], r["report_date"], r["metric"])


def stored_max_date(rows, contract, report):
    d = [r["report_date"] for r in rows
         if r["contract"] == contract and r["report"] == report]
    return max(d) if d else None


# ---------------------------------------------------------------- dashboard

class C:
    def __init__(self, on):
        self.on = on

    def __call__(self, s, code):
        return "\033[%sm%s\033[0m" % (code, s) if self.on else s

    def g(self, s): return self(s, "32")
    def r(self, s): return self(s, "31")
    def b(self, s): return self(s, "1")
    def d(self, s): return self(s, "2")
    def y(self, s): return self(s, "33")


def nama_laporan(report):
    if report.startswith("legacy"):
        return "Legacy"
    if report.startswith("tff"):
        return "Traders in Financial Futures"
    return "Disaggregated"


def pivot(rows, contract, report, date):
    return {r["metric"]: _num(r["value"]) for r in rows
            if r["contract"] == contract and r["report"] == report
            and r["report_date"] == date}


def dashboard(rows, contracts, reports, c):
    L = []
    L.append(c.b("COTDESK — CFTC Commitments of Traders"))
    L.append(c.d("dibuat %s" % datetime.now(timezone.utc)
                 .strftime("%Y-%m-%d %H:%M UTC")))
    for contract in contracts:
        for report in reports:
            dates = sorted({r["report_date"] for r in rows
                            if r["contract"] == contract and r["report"] == report})
            if not dates:
                continue
            cur = pivot(rows, contract, report, dates[-1])
            _ds, _m, nets, index_on = REPORTS[report]
            label = CONTRACTS.get(contract, (None, contract))[1]
            combined = "Futures + Options" if "combined" in report else "Futures only"
            L.append("")
            L.append(c.b("%s · %s · %s" % (label, combined, nama_laporan(report))))
            L.append(c.d("posisi per %s · %d laporan riwayat (%s →)"
                         % (dates[-1], len(dates), dates[0])))
            L.append("")
            oi = cur.get("oi")
            chg = cur.get("chg_oi")
            L.append("  Open interest %s%s" % (
                c.b("{:>12,.0f}".format(oi) if oi else "n/a"),
                ("  vs laporan lalu {:+,.0f}".format(chg)) if chg is not None else ""))
            L.append("")
            L.append("  %-14s %10s %10s %11s %8s %8s" %
                     ("kategori", "long", "short", "net", "%OI", "Δ net"))
            L.append("  " + c.d("-" * 65))
            for name, lo, sh in nets:
                if name not in cur:
                    continue
                net = cur[name]
                dl = cur.get("chg_" + lo)
                ds = cur.get("chg_" + sh)
                dnet = (dl - ds) if (dl is not None and ds is not None) else None
                netstr = "{:>+11,.0f}".format(net)
                L.append("  %-14s %10s %10s %s %7s %8s" % (
                    name.replace("_net", ""),
                    "{:>10,.0f}".format(cur.get(lo) or 0),
                    "{:>10,.0f}".format(cur.get(sh) or 0),
                    c.g(netstr) if net >= 0 else c.r(netstr),
                    ("%+.1f" % cur["pct_oi_" + name]) if "pct_oi_" + name in cur else "-",
                    ("{:>+8,.0f}".format(dnet)) if dnet is not None else "-"))
            L.append("")
            for lab, _w in INDEX_WINDOWS:
                k = "%s_index_%s" % (index_on, lab)
                if k not in cur:
                    continue
                v = cur[k]
                bar = "█" * int(round(v / 5.0))
                tone = c.r if v >= 80 else (c.g if v <= 20 else c.y)
                L.append("  COT index %-3s %s  %s" % (lab, tone("%5.1f" % v), c.d(bar)))
            if any("index" in k for k in cur):
                L.append(c.d("  (%s dinormalisasi; >80 crowded long, <20 crowded short)" % index_on))
    L.append("")
    L.append(c.d("sumber: publicreporting.cftc.gov · sejak Des 2026 terbit Rabu dan Jumat "
                 "15:30 ET, lag 2 hari atau lebih (tidak bisa dipercepat)"))
    return "\n".join(L)


# ---------------------------------------------------------------- ekspor

def export(rows, contracts, reports):
    os.makedirs(EXPORT_DIR, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d")
    latest = {}
    for contract in contracts:
        for report in reports:
            dates = sorted({r["report_date"] for r in rows
                            if r["contract"] == contract and r["report"] == report})
            if not dates:
                continue
            latest["%s.%s" % (contract, report)] = {
                "report_date": dates[-1],
                "values": pivot(rows, contract, report, dates[-1]),
            }
            # pivot lebar: satu baris per tanggal, untuk dibuka di spreadsheet
            sub = [r for r in rows if r["contract"] == contract and r["report"] == report]
            metrics = sorted({r["metric"] for r in sub})
            by_date = {}
            for r in sub:
                by_date.setdefault(r["report_date"], {})[r["metric"]] = r["value"]
            path = os.path.join(EXPORT_DIR, "cot_%s_%s_wide.csv" % (contract, report))
            with open(path, "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["report_date"] + metrics)
                for d in sorted(by_date):
                    w.writerow([d] + [by_date[d].get(m, "") for m in metrics])

    with open(os.path.join(EXPORT_DIR, "cot_latest_%s.json" % stamp), "w") as f:
        json.dump(latest, f, indent=2, sort_keys=True)

    L = ["# COT emas dan mata uang — %s" % stamp, ""]
    for key in sorted(latest):
        contract, report = key.split(".", 1)
        cur = latest[key]["values"]
        _ds, _m, nets, index_on = REPORTS[report]
        L += ["## %s · %s · %s" % (
                  CONTRACTS.get(contract, (None, contract))[1],
                  "Futures + Options" if "combined" in report else "Futures only",
                  nama_laporan(report)),
              "",
              "Posisi per **%s**. Open interest %s kontrak%s." % (
                  latest[key]["report_date"],
                  "{:,.0f}".format(cur["oi"]) if cur.get("oi") else "n/a",
                  (", vs laporan lalu {:+,.0f}".format(cur["chg_oi"])) if cur.get("chg_oi") is not None else ""),
              "",
              "| Kategori | Long | Short | Net | % OI | Δ net vs laporan lalu |",
              "|---|---:|---:|---:|---:|---:|"]
        for name, lo, sh in nets:
            if name not in cur:
                continue
            dl, ds = cur.get("chg_" + lo), cur.get("chg_" + sh)
            dnet = (dl - ds) if (dl is not None and ds is not None) else None
            L.append("| %s | %s | %s | %s | %s | %s |" % (
                name.replace("_net", ""),
                "{:,.0f}".format(cur.get(lo) or 0), "{:,.0f}".format(cur.get(sh) or 0),
                "**{:+,.0f}**".format(cur[name]),
                ("%+.1f%%" % cur["pct_oi_" + name]) if "pct_oi_" + name in cur else "—",
                "{:+,.0f}".format(dnet) if dnet is not None else "—"))
        L.append("")
        parts = ["%s **%.1f**" % (lab, cur["%s_index_%s" % (index_on, lab)])
                 for lab, _w in INDEX_WINDOWS if "%s_index_%s" % (index_on, lab) in cur]
        if parts:
            L += ["COT index `%s` — %s. (>80 crowded long, <20 crowded short.)"
                  % (index_on, " · ".join(parts)), ""]
    L += ["---", "",
          "Sumber: publicreporting.cftc.gov. Terbit Rabu dan Jumat 15:30 ET —",
          "lag 2 hari atau lebih yang tidak bisa dipercepat dari sumber mana pun.",
          "Riwayat lengkap format long: `data/cot_long.csv`. Dihasilkan `cot.py`."]
    with open(os.path.join(EXPORT_DIR, "cot_%s.md" % stamp), "w") as f:
        f.write("\n".join(L) + "\n")
    return len(latest)


# ---------------------------------------------------------------- main

def main():
    p = argparse.ArgumentParser(description="CFTC COT emas dan mata uang, format long")
    p.add_argument("--contract", action="append", choices=sorted(CONTRACTS),
                   help="ulangi untuk beberapa kontrak (default: gold + 8 mata uang)")
    p.add_argument("--report", action="append", choices=sorted(REPORTS),
                   help="default: semua yang berlaku per kontrak")
    p.add_argument("--rebuild", action="store_true",
                   help="tarik ulang seluruh riwayat walau tidak ada rilis baru")
    p.add_argument("--since", help="batasi riwayat mulai YYYY-MM-DD")
    p.add_argument("--json", action="store_true", help="rilis terakhir sebagai JSON")
    p.add_argument("--no-save", action="store_true")
    p.add_argument("--no-color", action="store_true")
    a = p.parse_args()

    contracts = a.contract or DEFAULT_CONTRACTS
    reports = a.report or DEFAULT_REPORTS
    c = C(sys.stdout.isatty() and not a.no_color)

    existing = read_long()
    kept = [r for r in existing
            if not (r["contract"] in contracts and r["report"] in reports)]
    fresh, errors, fetched = [], [], 0

    for contract in contracts:
        code = CONTRACTS[contract][0]
        for report in reports:
            if not berlaku(contract, report):
                continue
            dataset = REPORTS[report][0]
            have = stored_max_date(existing, contract, report)
            try:
                newest = latest_report_date(dataset, code)
            except Exception as e:
                errors.append("%s/%s: cek tanggal gagal — %s: %s"
                              % (contract, report, type(e).__name__, e))
                kept += [r for r in existing
                         if r["contract"] == contract and r["report"] == report]
                continue

            if newest and have and newest <= have and not a.rebuild:
                # Belum ada rilis baru: pertahankan yang tersimpan, jangan tarik ulang.
                kept += [r for r in existing
                         if r["contract"] == contract and r["report"] == report]
                continue

            try:
                raw = fetch_series(dataset, code, a.since,
                                   [src for src, _m, _u in REPORTS[report][1]])
                fresh += to_long(raw, contract, code, report)
                fetched += 1
            except Exception as e:
                errors.append("%s/%s: tarik data gagal — %s: %s"
                              % (contract, report, type(e).__name__, e))
                kept += [r for r in existing
                         if r["contract"] == contract and r["report"] == report]

    rows = sorted(kept + fresh, key=sort_key)

    if a.json:
        out = {}
        for contract in contracts:
            for report in reports:
                dates = sorted({r["report_date"] for r in rows
                                if r["contract"] == contract and r["report"] == report})
                if dates:
                    out["%s.%s" % (contract, report)] = {
                        "report_date": dates[-1],
                        "values": pivot(rows, contract, report, dates[-1])}
        print(json.dumps(out, indent=2, sort_keys=True))
    else:
        print(dashboard(rows, contracts, reports, c))

    if not a.no_save and rows:
        write_long(rows)
        n = export(rows, contracts, reports)
        if not a.json:
            print("")
            print(c.d("  data/cot_long.csv · %d baris long · %d seri diekspor%s"
                      % (len(rows), n,
                         "" if fetched else " · tidak ada rilis baru, riwayat dipertahankan")))

    if errors:
        print("")
        print(c.r("SOURCE ERRORS"))
        for e in errors:
            print("  " + e)
        return 1 if not rows else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
