# clouddesk — rencana 7 hari (13–19 Des 2026)

Tujuan: semua pipeline data yang bisa jalan tanpa Mac pindah ke server cloud gratis
(GitHub Actions), dengan satu dashboard (GitHub Pages) yang diperbarui otomatis.

## Server

| Peran | Layanan | Biaya |
|---|---|---|
| Penjadwal + mesin olah data | GitHub Actions (cron, Ubuntu, Python 3.11) | gratis (repo publik: tanpa batas menit; privat: 2.000 menit/bln) |
| Hosting dashboard | GitHub Pages (folder `site/`) | gratis untuk repo publik |
| Penyimpanan data besar (cot_long.csv 25 MB) | Actions cache, bukan commit | gratis (batas 10 GB) |
| Rahasia (FRED key, dll.) | GitHub Secrets | gratis (opsional untuk FRED: tanpa kunci, seri ditarik dari CSV publik) |

Hanya JSON ringkas (`site/data/*.json`) yang di-commit, jadi repo tetap kecil.

## Jadwal

| Hari | Tanggal | Pekerjaan | Status |
|---|---|---|---|
| 1 | Min 13 Des | Kerangka repo, workflow, dashboard, **cotdesk** | ✅ selesai |
| 2 | Sen 14 Des | Buat repo GitHub + push, aktifkan Pages; uji run pertama di cloud | ✅ selesai 13 Des (repo publik, Pages aktif) |
| 3 | Sel 15 Des | **macrodesk**: kurva Treasury T+0, breakeven, NY Fed, ZQ/policy_now | ✅ maju ke 13 Des; Yahoo tidak diblokir dari IP Actions |
| 4 | Rab 16 Des | **econ** (FRED via Secrets, BLS, H.15) + kalender rilis 7 hari | ✅ maju ke 13 Des; FRED lewat CSV publik selama Secret belum ada |
| 5 | Kam 17 Des | **fomcdesk** (cek perubahan pernyataan/notulen) + recap harga dari Yahoo | ✅ maju ke 13 Des; panel FOMC (selisih pernyataan, SEP, dot) + panel Harga |
| 6 | Jum 18 Des | Dashboard lengkap: tab per divisi, grafik, tanda "data basi", notifikasi gagal | ✅ maju ke 13 Des; tab Ringkasan + status run, workflow jaga membuka/menutup issue |
| 7 | Sab 19 Des | Audit: bandingkan angka cloud vs lokal; matikan launchd yang sudah pindah | ✅ maju ke 13 Des; 125/126 cek identik, kalender diperbaiki ([AUDIT.md](AUDIT.md)); launchd lokal tetap jalan karena agent divisi membaca CSV lokal |

## Yang TIDAK pindah ke cloud (tetap di Mac)

| Pipeline | Alasan |
|---|---|
| MT5 / pembukuan Clara | butuh terminal MT5 (Wine) + data akun privat — jangan pernah ke repo publik |
| TradingView (CDP, gambar, ekspor) | butuh aplikasi TradingView Desktop |
| geodesk (papan risiko) | isinya ditulis agent AI — di cloud perlu API berbayar |
| berita sesipasar (investing.com) | situs memblok IP server dan scraping melanggar ToS; tetap lokal |
| macrodesk, cotdesk, optdesk (launchd) | tetap jalan: agent divisi membaca CSV lokal dan `policy_now.py`; cloud = dashboard + cadangan (keputusan 13 Des) |

## Jadwal cron (UTC → WIB)

| Workflow | Cron UTC | WIB | Alasan |
|---|---|---|---|
| cotdesk | `30 1 * * *` | 08.30 tiap hari | cek rilis baru; CFTC kadang geser rilis ke Senin |
| macrodesk | `0 23 * * 1-5` | 06.00 Sel–Sab | kurva Treasury T+0 terbit ±15.30 ET |
| macrodesk | `30 14 * * 1-5` | 21.30 Sen–Jum | futures setelah rilis data 08.30 ET |
| econ | `45 13 * * 1-5` | 20.45 Sen–Jum | setelah rilis data 08.30 ET |
| econ | `30 23 * * 1-5` | 06.30 Sel–Sab | FRED/H.15 sore ET sudah terbit |
| fomc | `30 19 * * 1-5` | 02.30 Sel–Sab | pernyataan/notulen terbit 14.00 ET |
| fomc | `0 23 * * 1-5` | 06.00 Sel–Sab | cadangan, dan rilis 14.00 ET saat EDT (03.00 WIB) |
| harga | `15 22 * * 1-5` | 05.15 Sel–Sab | setelah penutupan New York 17.00 ET |
| harga | `0 9 * * 1-5` | 16.00 Sen–Jum | potret sesi Asia–London |
| jaga | `0 2 * * *` | 09.00 tiap hari | + otomatis setelah tiap workflow data selesai |
| wef | `0 23 * * *` + `0 11 * * *` | 06.00 + 18.00 tiap hari | ditambah 13 Des: judul WEF lewat Google News RSS |
| nbc | `20 */3 * * *` | tiap 3 jam (xx.20 UTC) | ditambah 13 Des: berita NBC News per kategori |
| bls | `45 13,15 * * 1-5` + `10 23 * * *` | 20.45 + 22.45 Sen–Jum, 06.10 tiap hari | ditambah 13 Des: rilis BLS per kategori + PDF |
| resmi | `35 */2 * * *` | tiap 2 jam (xx.35 UTC) | ditambah 13 Des: rilis The Fed + White House |
