# clouddesk

Pipeline data meja emas yang berjalan di **GitHub Actions** (gratis) dan tampil di
**GitHub Pages**. Mac tidak perlu menyala.

```
GitHub Actions (cron)  →  pipelines/<nama>/*.py  →  site/data/<nama>.json  →  commit
                                                                             ↓
                                              GitHub Pages ← workflow pages.yml
```

## Isi

| Folder | Isi |
|---|---|
| `.github/workflows/` | satu workflow per pipeline + `pages.yml` untuk terbit |
| `pipelines/<nama>/` | skrip Python stdlib (salinan dari `~/TC/<nama>`), plus `ringkas.py` → JSON dashboard |
| `site/` | dashboard statis: `index.html`, `app.js`, `style.css`, `data/*.json` |
| `alat/commit_data.sh` | commit data kalau berubah, push dengan rebase |

Data besar (mis. `cot_long.csv` ±100 MB) disimpan di **Actions cache**, bukan di-commit.
Kalau cache hilang (tidak dipakai 7 hari), run berikutnya menarik ulang seluruh riwayat
(beberapa menit untuk COT) dan tidak ada data yang hilang.

## Pipeline

| Pipeline | Workflow | Jadwal WIB | Status |
|---|---|---|---|
| cotdesk (CFTC COT emas + EUR, GBP, JPY, AUD, NZD, CHF, CAD, indeks USD) | `cotdesk.yml` | 08.30 tiap hari | ✅ |
| macrodesk (kurva Treasury T+0, breakeven, NY Fed, ZQ) | `macrodesk.yml` | 06.00 Sel–Sab + 21.30 Sen–Jum | ✅ |
| econ (inflasi BLS/PCE, tenaga kerja, 13 seri FRED, berita Fed, kalender rilis) | `econ.yml` | 20.45 Sen–Jum + 06.30 Sel–Sab | ✅ |
| fomc (keputusan, selisih pernyataan, SEP, dot plot, rilis pers Fed) | `fomc.yml` | 02.30 + 06.00 Sel–Sab | ✅ |
| harga (recap Yahoo: emas GC=F, perak, DXY, UST 10Y, S&P 500, WTI) | `harga.yml` | 05.15 Sel–Sab + 16.00 Sen–Jum | ✅ |
| wef (judul World Economic Forum 30 hari lewat Google News RSS; weforum.org tanpa RSS/API dan memblokir bot) | `wef.yml` | 06.00 + 18.00 tiap hari | ✅ |
| nbc (berita NBC News 14 hari: RSS resmi feeds.nbcnews.com + Google News site:nbcnews.com; saring perang, Iran, minyak, emas, ekonomi, suku bunga, Fed, presiden AS, pemerintahan, partai) | `nbc.yml` | tiap 3 jam | ✅ |
| bls (12 rilis BLS per kategori: sudah rilis + PDF, akan rilis, angka utama; BLS API v1 + kalender FRED + `jadwal_bls.json`) | `bls.yml` | 20.45 + 22.45 Sen–Jum + 06.10 tiap hari | ✅ |
| resmi (rilis The Fed + White House dari RSS resmi; kategori resmi + topik kata kunci) | `resmi.yml` | tiap 2 jam | ✅ |

## COT (tab Positioning)

Sumber: API resmi CFTC (`publicreporting.cftc.gov`), Futures + Options gabungan.

- **Emas** (COMEX 088691): Disaggregated (managed money) + Legacy; futures-only ikut disimpan untuk melihat porsi opsi.
- **Mata uang**: Traders in Financial Futures (leveraged funds) + Legacy untuk EUR, GBP, JPY, AUD, NZD, CHF, CAD (CME) dan indeks USD (ICE).
  Kontrak CME dihargai dalam USD per unit mata uang, jadi net positif = long mata uang itu terhadap USD; indeks USD sebaliknya.
- Tabel atas membandingkan semua pasar (net, perubahan dari laporan sebelumnya, COT index 52 dan 156 minggu kalender); tombol di bawahnya membuka rincian dan grafik tiap pasar.
- `cot.py` hanya meminta kolom yang dipakai (`$select`) supaya unduhan riwayat legacy menyusut lebih dari separuh.

## Peta live (tab Ringkasan)

Embed resmi yang dibuka langsung di browser, tanpa pipeline, semuanya difokuskan ke Selat Hormuz–Iran:
kapal (VesselFinder, 26,5 U 56,3 T zoom 6), pesawat (globe.adsb.lol, 29 U 54 T zoom 5), ombak
(Windy, 26,6 U 56,3 T zoom 6), iklim titik 27,35 U 55,20 T (climate-maps.com, rata-rata 1981–2010)
+ cuaca sekarang di titik itu (Open-Meteo). MarineTraffic dan PlaneFinder menolak dipasang di situs
lain (X-Frame-Options SAMEORIGIN, dicek 13 Des 2026), jadi hanya ditautkan. Data peta ini tidak
disimpan di repo.

## BLS, The Fed, White House

- **BLS**: www.bls.gov menolak skrip (403) dan syarat BLS melarang scraping, jadi angka diambil dari
  BLS API v1 (`api.bls.gov`, tanpa kunci; secret `BLS_API_KEY` opsional untuk kuota v2) dan tanggal
  dari kalender FRED + `pipelines/bls/jadwal_bls.json`. PDF hanya ditautkan, tidak diunduh.
  **Tiap Desember**: salin jadwal tahun berikutnya dari bls.gov/schedule/<tahun>/ ke `jadwal_bls.json`.
- **The Fed / White House**: RSS resmi (`federalreserve.gov/feeds`, `whitehouse.gov/news/feed/`,
  `whitehouse.gov/presidential-actions/feed/`). Feed hanya memuat item terbaru, jadi riwayat disimpan
  di JSON (Fed 120 hari, WH 60 hari). Topik ditebak dari kata kunci, hanya untuk menyaring.
- **Investing.com** (tab Kalender Investing): situsnya memblokir skrip (403), jadi dipakai widget resmi
  dari investing.com/webmaster-tools/economic-calendar (syaratnya disetujui pemilik repo 13 Des 2026).
  Tiga iframe `sslecal2.investing.com` (hari ini, minggu ini AS, minggu ini negara utama; `timeZone=27` =
  WIB). Tanpa pipeline dan tidak ada data yang disimpan. Baris atribusi Investing.com wajib tetap ada.

## Tata letak

Dashboard memakai seluruh lebar layar (ukuran dalam rem, ikut zoom browser). Kartu disusun flex-wrap,
daftar berita/rilis memakai kolom otomatis (`.daftar-berita`, minimal 28rem per kolom: 1 kolom di
ponsel, 4–5 kolom di monitor lebar). Grafik digambar ulang saat lebar berubah (ResizeObserver).

## Notifikasi gagal

Workflow `jaga` (`alat/jaga.py`) jalan setelah tiap workflow data selesai, plus 09.00 WIB tiap hari.
Kalau run terakhir gagal, data melewati `basiJam`, atau ada sumber yang gagal (`errors` di JSON),
ia membuka issue berlabel `jaga` (satu per pipeline). Issue itu masuk notifikasi GitHub (web, app,
email). Issue ditutup otomatis saat pipeline pulih. Uji: Actions → jaga → Run workflow → centang
"Buka issue uji", lalu jalankan sekali lagi tanpa centang untuk menutupnya.

Rencana lengkap seminggu: [ROADMAP.md](ROADMAP.md). Audit angka cloud vs lokal: [AUDIT.md](AUDIT.md).
Pipeline lokal di Mac (launchd) tetap jalan: agent divisi membaca CSV lokal, cloud jadi dashboard + cadangan.

## Jalankan lokal

```bash
cd pipelines/cotdesk && python3 cot.py --no-color && cd ../.. && python3 pipelines/cotdesk/ringkas.py
cd pipelines/macrodesk && python3 backfill.py --from 2025 && cd ../.. && python3 pipelines/macrodesk/ringkas.py
python3 pipelines/econ/ringkas.py    # FRED_API_KEY opsional; tanpa kunci pakai CSV publik FRED
python3 pipelines/fomc/ringkas.py    # unduh pertama ±16 MB dokumen Fed; PyMuPDF opsional
python3 pipelines/harga/ringkas.py
python3 pipelines/wef/ringkas.py
python3 pipelines/nbc/ringkas.py
python3 pipelines/bls/ringkas.py    # BLS_API_KEY opsional
python3 pipelines/resmi/ringkas.py
python3 -m http.server 8773 --directory site    # buka http://localhost:8773
```

## Menambah pipeline baru

1. Salin skrip ke `pipelines/<nama>/`, tambah `ringkas.py` yang menulis `site/data/<nama>.json`
   dengan field `dibuat_utc`.
2. Salin `cotdesk.yml` jadi `<nama>.yml`, ganti langkah jalankan + cron.
3. Tambah satu baris di `site/panels.js` (dengan `wf` dan `basiJam`), buat `site/panel-<nama>.js`
   yang mengisi `RENDER.<nama>`, dan tambah `<script>` di `index.html` (naikkan `?v=`).
   Tambahkan juga nama workflow-nya ke daftar `workflows:` di `jaga.yml`.
4. Kunci API → GitHub Secrets, dibaca lewat `env:` di workflow. Jangan di-commit.

## Aturan

- Jangan menaruh karakter non-ASCII yang tak terlihat (NBSP, U+202F) di kode yang diunggah lewat
  editor web: editor mengubahnya jadi spasi biasa. Pakai pola ASCII seperti `[^\S\n]`.
- Repo publik = data terlihat umum. Hanya data pasar publik. **Data akun MT5 tidak boleh masuk.**
- Cron GitHub bisa telat 5–30 menit; jangan pakai untuk sesuatu yang butuh tepat menit.
- Repo publik yang 60 hari tanpa commit akan dimatikan jadwalnya. Commit data harian
  otomatis mencegah ini.
