# Pemantauan Titik Panas Kabupaten Berau

[**Buka laporan Google Data Studio**](https://datastudio.google.com/reporting/3f0be9c8-3138-4f00-8c6c-d3f1886e7715/page/page_12345) · [Dashboard web](https://andrewyasin.github.io/hotspot-berau/) · [Unduh data deteksi (CSV)](https://raw.githubusercontent.com/andrewyasin/hotspot-berau/main/data/clean/hotspot_bmkg.csv)

Dashboard ini membantu masyarakat dan perangkat daerah melihat kapan dan di mana satelit mendeteksi titik panas di Kabupaten Berau. Diskominfo Kabupaten Berau berperan sebagai Walidata Daerah. Pengunjung dapat membuka dashboard melalui peramban tanpa memasang aplikasi atau menjalankan skrip.

> **Satu lokasi dapat terdeteksi beberapa kali.** Jumlah deteksi tidak sama dengan jumlah kebakaran. Kejadian kebakaran perlu dikonfirmasi di lapangan.

[Cara membaca indikator](#arti-empat-indikator) · [Evaluasi bulanan](#evaluasi-bulanan) · [Integrasi Google Sheets](#menggunakan-data-di-google-sheets-dan-data-studio) · [Panduan pengelola](#panduan-pengelola)

## Membaca laporan

Pilih periode, lalu gunakan filter kecamatan, kampung / kelurahan, tingkat kepercayaan atau satelit. Gunakan **Reset** untuk kembali ke tampilan awal. Jika akses laporan Google dibatasi, gunakan dashboard web.

| Halaman Google Data Studio | Yang dapat dilihat |
| --- | --- |
| Ringkasan | Indikator utama, peta sebaran, tren dan lima kecamatan dengan deteksi terbanyak |
| Tren Harian | Perubahan jumlah deteksi menurut tanggal, kategori kepercayaan dan satelit |
| Analisis Wilayah | Perbandingan kecamatan serta kampung / kelurahan dengan deteksi terbanyak |
| Detail Deteksi | Tanggal, jam WITA, wilayah, satelit, tingkat kepercayaan dan koordinat setiap catatan |

### Arti empat indikator

Seluruh angka mengikuti periode dan filter aktif. Contoh berikut berasal dari ekspor laporan **26 November–25 Desember 2026** tanpa penyaringan wilayah, satelit atau tingkat kepercayaan. Angka ini hanya contoh historis.

| Indikator | Cara menghitung dari data detail | Contoh |
| --- | --- | ---: |
| Total deteksi | Jumlah baris deteksi setelah penghapusan duplikat | 182 |
| Kepercayaan tinggi | Jumlah baris dengan `level` bernilai `Tinggi` | 2 |
| Kecamatan terdeteksi | Jumlah kecamatan berbeda dengan sedikitnya satu deteksi | 11 dari 13 |
| Hari dengan deteksi | Jumlah tanggal berbeda dengan sedikitnya satu deteksi | 24 dari 30 |

**Apakah kepercayaan tinggi berarti suhu lebih panas?** Tingkat kepercayaan menunjukkan seberapa yakin algoritme satelit mengenali titik panas. Kategori rendah, sedang dan tinggi tidak menyatakan suhu, luas area terbakar atau tingkat keparahan kebakaran.

**Mengapa hanya 11 kecamatan?** Dalam contoh tersebut, tidak ada catatan deteksi untuk Tanjung Redeb dan Maratua. Seluruh 13 kecamatan tetap termasuk dalam wilayah Kabupaten Berau.

**Mengapa 24 hari?** Pada 30 November 2026 terdapat 26 deteksi, tetapi tanggal itu hanya dihitung satu kali. Enam tanggal lain dalam periode contoh tidak memiliki catatan deteksi. Periksa kelengkapan arsip sebelum menafsirkan tanggal kosong.

### Membaca peta

Titik merah pada laporan Google menunjukkan lokasi deteksi. Titik yang berdekatan dapat bertumpuk. Gunakan tabel detail untuk menghitung dan memeriksa koordinat. Garis kabupaten, kecamatan dan kampung / kelurahan dari GADM bersifat indikatif dan tidak digunakan untuk penetapan batas resmi.

Peta laporan Google memakai skala tetap. Perbesar seluruh laporan agar titik dan batas tetap terlihat bersama. Untuk menjelajahi wilayah, gunakan [peta interaktif di dashboard web](https://andrewyasin.github.io/hotspot-berau/#peta).

## Sumber dan pembaruan

[API BMKG Kalimantan Timur](https://kaltim.bmkg.go.id/api/koordinat-hotspot) menyediakan data sumber. [GitHub Actions](https://github.com/andrewyasin/hotspot-berau/actions/workflows/scrape.yml) menjadwalkan pengambilan **empat kali sehari pada 01.30, 07.30, 13.30 dan 19.30 WITA**. Jadwal ini menunjukkan waktu percobaan pengambilan. Antrean GitHub, ketersediaan data BMKG, penyegaran Google Sheets dan cache laporan dapat memengaruhi waktu tampil.

1. Skrip memeriksa respons BMKG, menyaring Kabupaten Berau dan menggabungkan hasil ke arsip tanggal sumber.
2. Proses pengolahan menghapus duplikat berdasarkan lintang, bujur, tanggal, waktu dan satelit. Deteksi pada waktu atau satelit berbeda tetap dihitung.
3. Setelah validasi, proses publikasi mencocokkan rekap dengan data detail, menyusun evaluasi bulanan dan menghasilkan snapshot web. GitHub Actions menyimpan perubahan di folder `data/`. Google Data Studio membaca CSV melalui Google Sheets.

Bandingkan tanggal sumber di [latest.json](data/latest.json) dengan periode yang dipilih. Tanggal deteksi terakhir bisa lebih lama daripada tanggal pengambilan. Pintasan 7 dan 30 hari pada dashboard web berakhir pada tanggal arsip terakhir. Samakan rentang tanggal dan filter sebelum membandingkan kedua dashboard.

## Evaluasi bulanan

Laporan mutu diperbarui **setiap kali proses publikasi data berhasil**. Anda tidak perlu menunggu akhir bulan atau menjalankan komputer pribadi. Angka bulan berjalan masih dapat berubah.

Untuk melihat hasilnya, buka folder `data/evaluasi/` pada branch `main` di GitHub, lalu pilih tahun dan bulan yang ingin diperiksa. Folder ini dibuat saat proses publikasi pertama yang memuat fitur evaluasi berhasil menyimpan hasilnya. Jika belum muncul, periksa [riwayat pengambilan BMKG](https://github.com/andrewyasin/hotspot-berau/actions/workflows/scrape.yml) dan langkah penyimpanan data.

| Berkas | Kegunaan |
| --- | --- |
| `YYYY-MM.md` | Baca ringkasan satu bulan, misalnya `2026-11.md` untuk November 2026. Tersedia jumlah deteksi per kecamatan, kategori kepercayaan, hari aktif dan catatan mutu. |
| `rekap.json` | Bandingkan hasil pemeriksaan seluruh arsip, rekap antarbulan dan statistik jeda pengambilan. |
| `pengambilan.json` | Telusuri waktu pembaruan API dan pengambilan yang berhasil dicatat. Pemrosesan ulang dengan waktu pengambilan yang sama tidak menambah sampel. |

### Menafsirkan hasil

- **Hari aktif** memiliki setidaknya satu deteksi. **Hari berarsip dengan nol deteksi** memiliki arsip tanpa catatan titik panas di Berau. **Hari tanpa arsip** belum dapat dinilai. Periksa juga apakah tanggal itu mendahului awal pengamatan.
- **Arsip lengkap menurut tanggal** berarti setiap tanggal kalender memiliki arsip. Kelengkapan lintasan satelit tetap perlu diperiksa. Bandingkan periode dengan cakupan tanggal dan sensor yang sepadan.
- **Selisih wilayah** menunjukkan perbedaan antara label kecamatan sumber dan hasil pencocokan koordinat dengan peta indikatif. Periksa titik tanpa label kampung / kelurahan secara terpisah.
- **Jeda pengambilan** dihitung dari waktu pembaruan API (`updatedAt`) hingga pengambilan (`scrapedAt`). Median dan persentil ke-95 memakai seluruh sampel valid yang tersimpan. Periksa jumlah sampel sebelum menilai kinerja. Waktu hingga data terlihat di dashboard dan kegagalan proses perlu diperiksa terpisah.

Lihat [panduan pemeriksaan berkala dan contoh hasil uji](docs/pemeriksaan-berkala.md) untuk menelusuri temuan dan mencatat tindak lanjut. Simpan catatan rapat dan bukti penggunaan internal di penyimpanan instansi.

## Menggunakan data di Google Sheets dan Data Studio

Untuk membuat laporan sendiri, siapkan dua tab kosong di Google Sheets. Tempel setiap formula di sel A1 pada tab terpisah, lalu hubungkan tab yang diperlukan melalui konektor Google Sheets. Gunakan baris pertama sebagai nama kolom.

**Tab Detail** memuat satu baris per deteksi. Gunakan untuk peta, filter satelit, kampung / kelurahan dan keempat indikator.

```text
=IMPORTDATA("https://raw.githubusercontent.com/andrewyasin/hotspot-berau/main/data/clean/hotspot_bmkg.csv")
```

- Atur `tanggal` sebagai tanggal, `lat` dan `lon` sebagai angka desimal. Periksa pemisah desimal jika koordinat terbaca sebagai teks.
- Tampilkan kolom `desa` dengan label **Kampung / kelurahan**. Nama teknis CSV dipertahankan untuk kompatibilitas. Kolom `kecamatan` mengikuti sumber, sedangkan `kecamatan_peta` berasal dari pencocokan spasial.
- Gunakan jumlah baris untuk total deteksi dan filter `level = Tinggi` untuk deteksi berkepercayaan tinggi. Gunakan `COUNT_DISTINCT(kecamatan)` dan `COUNT_DISTINCT(tanggal)` untuk menghitung wilayah dan hari yang memiliki deteksi.

**Tab Harian** memuat rekap per kecamatan dan tanggal arsip. Gunakan `SUM(n_all)` untuk total deteksi dan `SUM(n_tinggi)` untuk kategori tinggi.

```text
=IMPORTDATA("https://raw.githubusercontent.com/andrewyasin/hotspot-berau/main/data/mart/harian_kecamatan.csv")
```

Baris rekap dengan `n_all = 0` tetap ada untuk kombinasi kecamatan dan tanggal yang dicakup rekap. Jika menghitung hari atau kecamatan dengan deteksi dari tab ini, saring `n_all > 0` terlebih dahulu. Menjumlahkan rekap setelah menggabungkannya dengan banyak baris detail dapat menggandakan angka.

Jika memakai salinan repositori sendiri, ganti pemilik, nama repositori dan branch pada kedua URL. Periksa hasil impor sebelum memakai laporan.

## Panduan pengelola

### Menjalankan dashboard web

Ekstrak seluruh ZIP dan buka `index.html` di Chrome atau Edge modern. Untuk pengujian HTTP, jalankan `python -m http.server 8000 --bind 127.0.0.1` di akar proyek dan buka [localhost](http://127.0.0.1:8000). Berkas HTML mandiri dapat dibuat dengan `python scripts/portable.py Hotspot-Berau.html`. Salinan mandiri menyimpan data saat dibuat dan perlu dibuat ulang setelah pembaruan.

Pilih tanggal atau pintasan 7 hari, 30 hari, atau semua tanggal. Pintasan berakhir pada tanggal arsip terakhir. Pilih batang untuk mempersempit rentang. Filter mengikuti perpindahan halaman selama sesi. Prediksi dan kualitas menilai seluruh arsip. Gunakan filter kecamatan untuk memilih label sumber secara persis. Pencarian tabel mencakup semua kolom. Ekspor memuat semua hasil pencarian, termasuk halaman berikutnya.

### Struktur proyek

- `index.html`, `style.css`, `app.js` dan `map.js` menyediakan tujuh tampilan melalui rute hash GitHub Pages. Peta menggunakan kanvas lokal, tanpa CDN atau permintaan tile.
- `data/history/YYYY-MM-DD.json` menyimpan gabungan pengambilan pada tanggal sumber. `data/latest.json` menyimpan respons terakhir yang disaring. Jumlah keduanya dapat berbeda.
- `scripts/common.py` menyeragamkan dimensi. `geo.py` memakai Shapely dan `polygon.py` menyediakan alternatif untuk pelabelan kampung tanpa Shapely.
- `scripts/build.py` menghasilkan data bersih, mart, histori dan kualitas. `checks.py` dan `publish.py` memeriksa konsistensi sebelum menghasilkan `data/snapshot.js`. Tampilan web memakai satu snapshot agar tidak mencampur versi tabel.
- [`scripts/audit_monitoring.py`](scripts/audit_monitoring.py) memeriksa rincian dan rekap. [`scripts/monthly.py`](scripts/monthly.py) menyusun laporan per bulan dan mencatat jeda pengambilan saat dipanggil oleh `scripts/publish.py`.
- `scripts/firms.py`, `weather.py`, `features.py`, `model.py` dan `predict.py` adalah alur riset terpisah. Tidak ada keluaran model yang otomatis menjadi prakiraan publik.

### Operasi rutin

Gunakan Python 3.11 seperti pada workflow pengambilan data dan lingkungan virtual terpisah. Untuk pemantauan cukup pasang `python -m pip install "pandas>=2.2,<4" "shapely>=2,<3"`. Untuk riset gunakan `python -m pip install -r requirements.txt`. Selalu kerjakan di branch terpisah. Jangan menyalin folder data lama di atas arsip terbaru.

Untuk memeriksa data yang sudah tersedia tanpa mengambil data baru atau menulis ulang laporan, jalankan perintah berikut dari akar repositori.

```sh
python scripts/audit_monitoring.py
python -m unittest discover -s tests -p "test_mon*.py" -v
```

Untuk membangun ulang keluaran, gunakan urutan berikut. Lewati langkah pertama jika hanya mengolah arsip yang ada.

```sh
# Hanya untuk pengambilan baru dari API
python scripts/scrape.py

# Rebuild dari arsip yang ada dimulai di sini
python scripts/build.py
python scripts/checks.py
python scripts/publish.py
python -m unittest discover -s tests
```

Sebelum menerbitkan snapshot, proses mencocokkan empat hitungan untuk setiap kecamatan dan tanggal berarsip, yaitu total deteksi, kepercayaan tinggi, VIIRS dan NOAA20. Jika hitungan berbeda, proses berhenti sebelum commit otomatis. Periksa pesan kesalahan, telusuri rincian pada tanggal dan kecamatan terkait, lalu ulangi validasi. Catatan hari kosong dan perbedaan spasial tetap perlu ditinjau meskipun semua hitungan cocok.

Uji antarmuka memakai Node 22 atau lebih baru, Chrome dan Playwright lokal (`npm install --no-save --package-lock=false playwright`). Jalankan `node tests/browser.cjs` dan `node tests/http.cjs`. Angka regresi pada kedua tes browser mengikuti snapshot 18 Desember 2026. Hitung ulang nilai acuan dari CSV saat mengganti periode. Uji HTTP memakai server loopback dan menyimulasikan kehilangan snapshot.

### Pemeliharaan dan rilis

1. Tinjau hasil pemeriksaan, sumber, hak publikasi BMKG dan izin redistribusi batas. Konfirmasi dengan pengampu geospasial sebelum menyebut batas resmi. Pastikan tanggal pada main belum maju. Jika maju, gabungkan main ke branch pengembangan dan rebuild dari arsip gabungan sebelum merge.
2. Setelah persetujuan produksi, gunakan GitHub Pages dengan sumber GitHub Actions dan variabel repositori `PUBLISH_PAGES=true` hanya jika izin publikasi sudah jelas. Workflow scrape menyediakan job Pages khusus main. Jika variabel tidak bernilai `true`, job `refresh-branch-pages` meminta build Pages hanya ketika sumber publikasi adalah branch `main`. Pengaturan akun dan rahasia tidak diubah oleh kode ini.
3. Jalankan workflow scrape manual di main setelah persetujuan atau tunggu jadwal. Jadwal UTC tercantum di [scrape.yml](.github/workflows/scrape.yml). Periksa log validasi, commit data dan deployment. Bandingkan tanggal, total dan unduhan pada situs dengan CSV.
4. Jika data terlambat, periksa tanggal sumber, waktu pengambilan, status job, izin branch dan publikasi. Jika push ditolak, jalankan ulang dari head terbaru. Jangan melakukan force push. Tinjau hari kosong dengan produsen data dan simpan bukti koreksi.
5. Jika rilis rusak, matikan publikasi otomatis, pulihkan kode terakhir yang lulus melalui PR revert, pertahankan semua arsip dan bangun ulang. Periksa rekap lintas sensor setiap bulan dan bandingkan label administrasi saat batas diperbarui.

### Penelitian prediksi

Simpan `FIRMS_MAP_KEY` hanya di secret. Lihat `python scripts/firms.py avail` untuk ketersediaan. Ambil rentang yang diverifikasi dengan `python scripts/firms.py backfill SP YYYY-MM-DD YYYY-MM-DD` atau produk NRT sesuai cakupan. `python scripts/weather.py` mengambil cuaca harian. Periksa cakupan WITA lintas tanggal UTC. Catat di `data/raw/firms/coverage.csv` dengan header `tanggal,complete` dan tanggal ISO unik. Nilai 1 hanya bila hari penuh telah diverifikasi, 0 untuk lainnya. File tidak dibuat otomatis dari jumlah titik. Simpan bukti kelengkapan secara terpisah.

Gunakan `python scripts/model.py` untuk evaluasi dan `python scripts/predict.py` hanya dengan model tepercaya hasil pelatihan internal. Jangan memuat joblib dari pihak luar. Model memerlukan sedikitnya 365 tanggal pelatihan serta 90 tanggal uji dan variasi target. Syarat ini adalah batas minimum teknis, bukan jaminan akurasi. Perlu validasi berulang lintas musim dan interval terkalibrasi sebelum rilis. Lihat [audit](AUDIT.md).
