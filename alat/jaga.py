#!/usr/bin/env python3
"""Penjaga clouddesk: notifikasi kalau pipeline bermasalah.

Untuk tiap panel di site/panels.js yang punya file + wf + basiJam:
  - run terakhir workflow-nya gagal (job gagal, atau job tarik dibatalkan/timeout)
  - data basi (dibuat_utc lebih tua dari basiJam)
  - sebagian sumber gagal (field errors di JSON tidak kosong)
Satu issue berlabel "jaga" per pipeline: dibuka saat ada masalah, diberi komentar kalau
masalahnya berubah, ditutup otomatis saat pulih. Issue = notifikasi GitHub (web, app, email)
ke pemilik repo yang menonton repo ini.

Tanpa GITHUB_TOKEN: hanya mencetak hasil (uji lokal). JAGA_UJI=true membuka issue uji.
Stdlib saja.
"""

import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.environ.get("GITHUB_REPOSITORY", "ortzrnn-dotcom/clouddesk")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
UJI = os.environ.get("JAGA_UJI", "").lower() == "true"
API = "https://api.github.com"
LABEL = "jaga"
DASBOR = "https://%s.github.io/%s/" % tuple(REPO.split("/"))


def api(metode, path, data=None):
    kepala = {"Accept": "application/vnd.github+json", "User-Agent": "clouddesk-jaga"}
    if TOKEN:
        kepala["Authorization"] = "Bearer " + TOKEN
    req = urllib.request.Request(API + path, method=metode, headers=kepala,
                                 data=json.dumps(data).encode() if data is not None else None)
    with urllib.request.urlopen(req, timeout=30) as r:
        isi = r.read()
        return json.loads(isi) if isi else None


def daftar_panel():
    teks = open(os.path.join(ROOT, "site", "panels.js"), encoding="utf8").read()
    out = []
    for blok in re.findall(r"\{[^{}]*\}", teks):
        ambil = lambda k: (re.search(k + r':\s*"([^"]*)"', blok) or [None, None])[1]  # noqa: E731
        jam = re.search(r"basiJam:\s*([\d\s*]+)", blok)
        if ambil("file") and ambil("wf") and jam:
            # basiJam hanya berisi angka dan "*" (dijamin regex di atas)
            out.append({"id": ambil("id"), "nama": ambil("nama"), "file": ambil("file"),
                        "wf": ambil("wf"), "basiJam": eval(jam.group(1))})
    return out


def daftar_error(d):
    e = d.get("errors")
    if isinstance(e, list):
        return [str(x) for x in e]
    if isinstance(e, dict):
        return ["%s: %s" % (k, v) for k, v in e.items()]
    return []


def run_terakhir(wf):
    r = api("GET", "/repos/%s/actions/workflows/%s.yml/runs?per_page=1&status=completed" % (REPO, wf))
    run = (r.get("workflow_runs") or [None])[0]
    if not run:
        return None, []
    jobs = api("GET", "/repos/%s/actions/runs/%d/jobs" % (REPO, run["id"])).get("jobs", [])
    # Deploy Pages yang dibatalkan karena deploy lebih baru (concurrency) bukan masalah.
    buruk = [j["name"] for j in jobs if j["conclusion"] in ("failure", "timed_out")
             or (j["name"] == "tarik" and j["conclusion"] == "cancelled")]
    return run, buruk


def periksa(p, sekarang):
    masalah = []
    try:
        d = json.load(open(os.path.join(ROOT, "site", p["file"]), encoding="utf8"))
        dibuat = datetime.strptime(d["dibuat_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        umur = (sekarang - dibuat).total_seconds() / 3600
        if umur > p["basiJam"]:
            masalah.append("Data basi: dibuat %.0f jam lalu (%s UTC), batas %d jam." % (
                umur, d["dibuat_utc"][:16].replace("T", " "), p["basiJam"]))
        err = daftar_error(d)
        if err:
            masalah.append("Sebagian sumber gagal: " + "; ".join(err)[:600])
    except Exception as e:  # noqa: BLE001
        masalah.append("Data %s tidak terbaca: %s" % (p["file"], e))
    try:
        run, buruk = run_terakhir(p["wf"])
        if buruk:
            masalah.insert(0, "Run terakhir %s gagal (job: %s): %s" % (p["wf"], ", ".join(buruk), run["html_url"]))
    except Exception as e:  # noqa: BLE001
        print("  peringatan: status run %s tidak terbaca: %s" % (p["wf"], e))
    return masalah


def kelola_issue(hasil):
    try:
        api("POST", "/repos/%s/labels" % REPO, {"name": LABEL, "color": "d28e05",
                                                 "description": "dibuka otomatis oleh workflow jaga"})
    except urllib.error.HTTPError:
        pass  # label sudah ada
    terbuka = api("GET", "/repos/%s/issues?labels=%s&state=open&per_page=100" % (REPO, LABEL))
    per_judul = {i["title"]: i for i in terbuka if "pull_request" not in i}
    for p, masalah in hasil:
        judul = "[jaga] %s bermasalah" % p["nama"]
        isu = per_judul.get(judul)
        badan = "\n".join("- " + m for m in masalah)
        if masalah and not isu:
            api("POST", "/repos/%s/issues" % REPO, {
                "title": judul, "labels": [LABEL],
                "body": "Penjaga clouddesk menemukan masalah:\n\n%s\n\nDashboard: %s#%s\n\n"
                        "Issue ini ditutup otomatis saat pipeline pulih." % (badan, DASBOR, p["id"])})
            print("  issue dibuka: %s" % judul)
        elif masalah and isu:
            komentar = api("GET", "/repos/%s/issues/%d/comments?per_page=100" % (REPO, isu["number"]))
            terakhir = komentar[-1]["body"] if komentar else (isu.get("body") or "")
            if badan not in terakhir:
                api("POST", "/repos/%s/issues/%d/comments" % (REPO, isu["number"]),
                    {"body": "Masalah berubah:\n\n" + badan})
                print("  issue diperbarui: %s" % judul)
        elif isu:
            api("POST", "/repos/%s/issues/%d/comments" % (REPO, isu["number"]),
                {"body": "Pulih: pemeriksaan %s UTC tidak menemukan masalah." % datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")})
            api("PATCH", "/repos/%s/issues/%d" % (REPO, isu["number"]), {"state": "closed", "state_reason": "completed"})
            print("  issue ditutup: %s" % judul)


def main():
    sekarang = datetime.now(timezone.utc)
    hasil = [(p, periksa(p, sekarang)) for p in daftar_panel()]
    hasil.append(({"id": "ringkasan", "nama": "Uji notifikasi"},
                  ["Uji notifikasi dari workflow jaga (bukan gangguan nyata). Jalankan jaga lagi tanpa uji untuk menutupnya."]
                  if UJI else []))
    for p, m in hasil:
        print("%-16s %s" % (p["nama"], "OK" if not m else " | ".join(m)))
    if not TOKEN:
        print("(tanpa GITHUB_TOKEN: issue tidak disentuh)")
        return 0
    kelola_issue(hasil)
    return 0


if __name__ == "__main__":
    sys.exit(main())
