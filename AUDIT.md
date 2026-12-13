# Audit cloud vs lokal — 13 Des 2026

Angka JSON dashboard (`site/data/*.json`, hasil GitHub Actions) dibandingkan dengan berkas
pipeline lokal di Mac untuk tanggal data yang sama. Toleransi: 0,005 untuk persen, 0 untuk
kontrak COT dan suku bunga NY Fed, 0,01 untuk COT index (cloud membulatkan ke 2 desimal).

## Hasil

| Pipeline | Cek | Sama | Pembanding lokal |
|---|---|---|---|
| macro | 41 | 40 | `macrodesk/data/curve_history.csv` (kurva nominal/riil/breakeven 2026-12-11, Δ1 dan Δ20 hari), `snapshots.csv` (EFFR, SOFR, OBFR, BGCR, TGCR, `hike_prob_ok`) |
| cot | 34 | 34 | `cotdesk/export/cot_gold_{disagg,legacy}_combined_wide.csv` (posisi 2026-12-08: OI, long/short/net tiap kategori, COT index 1 dan 3 tahun) |
| econ | 45 | 45 | `macrodesk/data/econ/fred.csv` (13 seri, tanggal + nilai), `dxy.csv`, `bls.csv` (CPI/PPI YoY dihitung ulang, pengangguran), `calendar_us.csv` |
| fomc | 6 | 6 | `fomcdesk/data/fomc_2026_rapat.csv` (rapat 9 Des: kisaran, IORB, ON RRP, suara) |
| harga | – | – | tidak ada pipeline lokal yang setara (recap Yahoo baru di cloud) |

Satu-satunya "beda" yang tersisa adalah jam pembuatan snapshot macro (cloud 21.09 UTC,
lokal 19.37 UTC), bukan angka.

## Ditemukan dan diperbaiki

- **Kalender rilis.** Tanpa `FRED_API_KEY`, cloud menaruh GDP dan PCE pada 28 Des (pola
  perkiraan); lokal, yang punya kunci, memakai tanggal resmi 23 Des. Cloud juga kehilangan
  Industrial Production 16 Des. Perbaikan: `calendar_us.py` kini membaca halaman publik
  `fred.stlouisfed.org/releases/calendar?rid=N&y=YYYY` saat kunci tidak ada. Run econ #4
  di cloud menghasilkan PPI 15 Des, Industrial Production 16 Des, GDP dan PCE 23 Des, semua
  `exact`, sama dengan lokal.

## Yang belum digantikan cloud

Cloud membuat JSON dashboard, bukan berkas yang dipakai agent divisi di Mac. Launchd lokal
masih menjadi sumber untuk:

| Pemakai di Mac | Berkas / skrip lokal | Ada di cloud? |
|---|---|---|
| divisi-makro | `macrodesk/data/curve_history.csv`, `econ/fred.csv`, `econ/dxy.csv`, `calendar_us.csv` | angka sama di JSON, tapi CSV-nya tidak sampai ke Mac |
| divisi-makro | `policy_now.py` (peluang Fed per kontrak ZQ), `macrodesk.py` DEKOMPOSISI | tidak |
| divisi-positioning, divisi-audit | `cotdesk/export/cot_gold_*_wide.csv` | angka sama di JSON, CSV tidak |
| divisi-positioning | optdesk (opsi COMEX) | tidak |
| laporan lokal | `report.py`, `gold_report.py`, `verify.py`, `gold.py --refresh` | tidak |

Mematikan `com.ranaortiza.macrodesk`, `com.ranaortiza.cotdesk` atau `com.ranaortiza.updateall`
sekarang akan membuat data agent basi. Pilihannya: biarkan launchd lokal tetap jalan (cloud
sebagai dashboard + cadangan), atau tambahkan langkah sinkron (cloud meng-commit CSV yang
dipakai agent, Mac menariknya) sebelum launchd dimatikan.

## Temuan sampingan

- `com.ranaortiza.optdesk` gagal tiap run sejak kontrak opsi Desember berakhir: log berisi
  "tidak ada instrumen untuk GC 202612 seri OG". Sukses terakhir 26 Nov 2026. Di luar cakupan
  audit ini; perlu perbaikan pemilihan kontrak di optdesk.

Skrip audit dijalankan lokal (membaca `~/TC`), tidak di-commit karena bergantung pada berkas Mac.
