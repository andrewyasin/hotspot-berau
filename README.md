# Hotspot Berau · V5

Dashboard pemantauan titik panas Kabupaten Berau untuk Diskominfo sebagai Walidata Daerah. Deteksi satelit merupakan indikasi panas. Verifikasi kejadian kebakaran tetap memerlukan pemeriksaan lapangan.

## Membuka dashboard

Ekstrak seluruh ZIP dan buka `index.html` di Chrome atau Edge modern. Untuk pengujian HTTP, jalankan `python -m http.server 8000 --bind 127.0.0.1` di akar proyek dan buka [localhost](http://127.0.0.1:8000). Berkas HTML mandiri dapat dibuat dengan `python scripts/portable.py Hotspot-Berau.html`. Salinan mandiri menyimpan data saat dibuat dan perlu dibuat ulang setelah pembaruan.

Pilih tanggal atau pintasan 7 hari, 30 hari, atau semua tanggal. Pintasan berakhir pada tanggal arsip terakhir. Pilih batang untuk mempersempit rentang. Filter mengikuti perpindahan halaman selama sesi. Prediksi dan kualitas menilai seluruh arsip. Gunakan filter kecamatan untuk memilih label sumber secara persis. Pencarian tabel mencakup semua kolom. Ekspor memuat semua hasil pencarian, termasuk halaman berikutnya.

## Struktur

- `index.html`, `style.css`, `app.js` dan `map.js` menyediakan tujuh tampilan melalui rute hash GitHub Pages. Peta menggunakan kanvas lokal, tanpa CDN atau permintaan tile.
- `data/history/YYYY-MM-DD.json` menyimpan gabungan pengambilan pada tanggal sumber. `data/latest.json` menyimpan respons terakhir yang disaring. Jumlah keduanya dapat berbeda.
- `scripts/common.py` menyeragamkan dimensi. `geo.py` memakai Shapely dan `polygon.py` menyediakan alternatif untuk pelabelan kampung tanpa Shapely.
- `scripts/build.py` menghasilkan data bersih, mart, histori dan kualitas. `checks.py` dan `publish.py` memeriksa konsistensi sebelum menghasilkan `data/snapshot.js`. Tampilan web memakai satu snapshot agar tidak mencampur versi tabel.
- `scripts/firms.py`, `weather.py`, `features.py`, `model.py` dan `predict.py` adalah alur riset terpisah. Tidak ada keluaran model yang otomatis menjadi prakiraan publik.

## Operasi rutin

Gunakan Python 3.12 dan lingkungan virtual terpisah. Untuk pemantauan cukup pasang `python -m pip install "pandas>=2.2,<4" "shapely>=2,<3"`. Untuk riset gunakan `python -m pip install -r requirements.txt`. Selalu kerjakan di branch terpisah. Jangan menyalin folder data lama di atas arsip terbaru.

```sh
# Hanya untuk pengambilan baru dari API
python scripts/scrape.py

# Rebuild dari arsip yang ada dimulai di sini
python scripts/build.py
python scripts/checks.py
python scripts/publish.py
python -m unittest discover -s tests
```

Uji antarmuka memakai Node 22 atau lebih baru, Chrome dan Playwright lokal (`npm install --no-save --package-lock=false playwright`). Jalankan `node tests/browser.cjs` dan `node tests/http.cjs`. Angka regresi pada kedua tes browser mengikuti snapshot 18 Desember 2026. Hitung ulang nilai acuan dari CSV saat mengganti periode. Uji HTTP memakai server loopback dan menyimulasikan kehilangan snapshot.

## Pemeliharaan dan rilis

1. Tinjau hasil pemeriksaan, sumber, hak publikasi BMKG dan izin redistribusi batas. Konfirmasi dengan pengampu geospasial sebelum menyebut batas resmi. Pastikan tanggal pada main belum maju. Jika maju, gabungkan main ke branch pengembangan dan rebuild dari arsip gabungan sebelum merge.
2. Setelah persetujuan produksi, gunakan GitHub Pages dengan sumber GitHub Actions dan variabel repositori `PUBLISH_PAGES=true` hanya jika izin publikasi sudah jelas. Workflow scrape menyediakan job Pages khusus main. Tanpa variabel tersebut job publikasi dilewati. Pengaturan akun dan rahasia tidak diubah oleh kode ini.
3. Jalankan workflow scrape manual di main setelah persetujuan atau tunggu jadwal. Jadwal UTC 05.30, 11.30, 17.30 dan 23.30. Waktu mulai aktual bergantung antrean GitHub. Periksa log validasi, commit data dan deployment. Bandingkan tanggal, total dan unduhan pada situs dengan CSV.
4. Jika data terlambat, periksa tanggal sumber, waktu pengambilan, status job, izin branch dan publikasi. Jika push ditolak, jalankan ulang dari head terbaru. Jangan melakukan force push. Tinjau hari kosong dengan produsen data dan simpan bukti koreksi.
5. Jika rilis rusak, matikan publikasi otomatis, pulihkan kode terakhir yang lulus melalui PR revert, pertahankan semua arsip dan bangun ulang. Periksa rekap lintas sensor setiap bulan dan bandingkan label administrasi saat batas diperbarui.

## Penelitian prediksi

Simpan FIRMS_MAP_KEY hanya di secret. Lihat `python scripts/firms.py avail` untuk ketersediaan. Ambil rentang yang diverifikasi dengan `python scripts/firms.py backfill SP YYYY-MM-DD YYYY-MM-DD` atau produk NRT sesuai cakupan. `python scripts/weather.py` mengambil cuaca harian. Periksa cakupan WITA lintas tanggal UTC. Catat di `data/raw/firms/coverage.csv` dengan header `tanggal,complete` dan tanggal ISO unik. Nilai 1 hanya bila hari penuh telah diverifikasi, 0 untuk lainnya. File tidak dibuat otomatis dari jumlah titik. Simpan bukti kelengkapan secara terpisah.

Gunakan `python scripts/model.py` untuk evaluasi dan `python scripts/predict.py` hanya dengan model tepercaya hasil pelatihan internal. Jangan memuat joblib dari pihak luar. Model memerlukan sedikitnya 365 tanggal pelatihan serta 90 tanggal uji dan variasi target. Syarat ini adalah batas minimum teknis, bukan jaminan akurasi. Perlu validasi berulang lintas musim dan interval terkalibrasi sebelum rilis. Lihat [audit](AUDIT.md).

## Website dan Looker Studio

Buka [dashboard daring](https://andrewyasin.github.io/hotspot-berau/). Untuk Pages yang bersumber dari branch main, workflow meminta build sesudah push otomatis. Jalur custom Pages tetap opsional.

Untuk laporan Google Data Studio / Looker Studio, gunakan satu formula per tab kosong Google Sheets di A1. Hubungkan tiap tab dengan konektor Google Sheets dan gunakan baris pertama sebagai header.

- Rekap harian lengkap per kecamatan, termasuk tanggal berarsip tanpa deteksi. Gunakan SUM(n_all) dan tanggal bertipe Date.

`=IMPORTDATA("https://raw.githubusercontent.com/andrewyasin/hotspot-berau/main/data/mart/harian_kecamatan.csv")`

- Detail untuk peta dan filter sensor. Gunakan jumlah baris deteksi. Periksa tipe kolom lat dan lon sebagai angka desimal dengan titik.

`=IMPORTDATA("https://raw.githubusercontent.com/andrewyasin/hotspot-berau/main/data/clean/hotspot_bmkg.csv")`

Hindari menjumlahkan rekap setelah digabung satu-ke-banyak dengan detail. Refresh Sheets dan cache laporan dapat tertinggal dari situs. Akses situs tidak memerlukan Google Sheets.
