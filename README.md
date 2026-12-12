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

Data besar (mis. `cot_long.csv` 25 MB) disimpan di **Actions cache**, bukan di-commit.
Kalau cache hilang (tidak dipakai 7 hari), run berikutnya menarik ulang seluruh riwayat
(±4 menit untuk COT) dan tidak ada data yang hilang.

## Pipeline

| Pipeline | Workflow | Jadwal WIB | Status |
|---|---|---|---|
| cotdesk (CFTC COT emas) | `cotdesk.yml` | 08.30 tiap hari | ✅ |

Rencana lengkap seminggu: [ROADMAP.md](ROADMAP.md).

## Jalankan lokal

```bash
cd pipelines/cotdesk && python3 cot.py --no-color && cd ../.. && python3 pipelines/cotdesk/ringkas.py
python3 -m http.server 8773 --directory site    # buka http://localhost:8773
```

## Menambah pipeline baru

1. Salin skrip ke `pipelines/<nama>/`, tambah `ringkas.py` yang menulis `site/data/<nama>.json`
   dengan field `dibuat_utc`.
2. Salin `cotdesk.yml` jadi `<nama>.yml`, ganti langkah jalankan + cron.
3. Tambah entri di `PANEL` (`site/app.js`) dan fungsi render-nya.
4. Kunci API → GitHub Secrets, dibaca lewat `env:` di workflow. Jangan di-commit.

## Aturan

- Repo publik = data terlihat umum. Hanya data pasar publik. **Data akun MT5 tidak boleh masuk.**
- Cron GitHub bisa telat 5–30 menit; jangan pakai untuk sesuatu yang butuh tepat menit.
- Repo publik yang 60 hari tanpa commit akan dimatikan jadwalnya. Commit data harian
  otomatis mencegah ini.
