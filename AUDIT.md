# Audit Hotspot Berau
18 Desember 2026 · Diskominfo Kabupaten Berau · Kandidat pengembangan V5

## Keputusan

Pakai main GitHub e81222c3945f932c0f319284ddc0e2cf1c6a651b sebagai dasar. Pertahankan riwayat, ubah antarmuka dan proses validasi. Tunda prakiraan publik serta rilis produksi. Angka di bawah adalah hasil pemeriksaan snapshot, bukan status langsung situs.

| Pemeriksaan | Hasil |
|---|---|
| V4 lokal | 67 arsip, 4 September–9 November 2026. Memiliki recent.json, pilihan periode dan konteks kabupaten sekitar. |
| ZIP main c71bec9 | 105 arsip sampai 17 Desember. Seluruh 67 arsip yang sama identik byte per byte. |
| Main GitHub e81222c | Dibanding ZIP main, perubahan hanya pada history.json, arsip 18 Desember, latest.json, mart kecamatan dan quality.json. Pengambilan 10.33 WITA berisi 85 deteksi Kaltim, 0 untuk Berau. |
| V5 | 106 berkas selama 106 hari. 6.067 baris mentah dan unik, tanpa penghapusan arsip. Tanggal 19 November–18 Desember memuat 253 deteksi. |

## Temuan dan perbaikan

| Area | Sebelum | V5 dan catatan |
|---|---|---|
| Antarmuka | Halaman produksi panjang, sejumlah label tetap menyebut hari ini. V4 memperbaiki periode tetapi tetap memakai satu halaman. | Tujuh rute, tanggal eksplisit, navigasi konsisten, pintasan rentang dan filter lintas halaman. Fokus pada Berau. Titik kabupaten tetangga V4 tidak dimasukkan. |
| Waktu | Scraper mengganti tanggal selain format delapan digit dengan tanggal komputer. Jeda jadwal terpanjang 12 jam. | Baca tanggal ISO atau ringkas, tolak tanggal mundur dan masa depan, jadwal usulan tiap enam jam. Peringatan bila tanggal sumber tertinggal atau pengambilan melebihi 12 jam. |
| Kelengkapan | Kalender penuh dapat memberi nilai nol pada tanggal tanpa berkas. Maratua hilang dari mart karena tidak ada deteksi. | Grid 13 kecamatan × 106 tanggal berarsip. Hari tanpa berkas dipisahkan. Tanggal 16 September, 12–13 November, 16 dan 18 Desember memiliki arsip kosong. Hari terakhir mungkin parsial. |
| Integritas | Pemeriksaan lama belum membatasi respons rusak sebelum tulis. | Maksimal empat percobaan BMKG untuk galat jaringan atau JSON, validasi total, tanggal, jam, lokasi, dan kategori. Penulisan atomik per file. Kegagalan sebelum commit mempertahankan versi publik sebelumnya. |
| Wilayah | Batas GADM disederhanakan, label berbeda berpotensi tercampur. | 6.038 titik terpetakan, 29 di luar poligon. Dari titik terpetakan, 423 berbeda kecamatan, 5.615 sama. Pisahkan label sumber dan peta, sertakan semua titik. |
| Peta | Ketergantungan pustaka dan tile eksternal. | Kanvas lon/lat lokal berorientasi utara, titik, klaster kisi 40 piksel, kepadatan visual dan dua lapisan. Kepadatan berubah menurut zoom, tidak untuk pengukuran luas atau risiko. Titik bertumpuk ditelaah melalui tabel. |
| Analisis | Perbandingan berpotensi dipengaruhi pergantian sensor. | Tren harian, pekan Senin–Minggu, bulan dan periode sama panjang. Perbandingan mentah belum dikoreksi terhadap cakupan sensor. Belum cukup riwayat untuk tren musiman tahunan. |
| Keamanan | Potensi kebocoran kunci lewat rincian galat FIRMS dan cakupan environment terlalu luas. | Batasi scope secret, hilangkan URL dari kegagalan FIRMS, CSP, pengamanan teks dan formula CSV, tindakan PR hanya baca. Audit berupa peninjauan kode dan pengujian defensif lokal. Tidak ada pentest, pemindaian dependensi atau sertifikasi keamanan. |
| Publikasi | Push bot dapat berjalan tanpa memicu build Pages. | Tahap Pages eksplisit terkunci pada main dan variabel persetujuan. Penyebab keterlambatan aktual belum terkonfirmasi. Status dashboard menunjukkan snapshot valid terakhir, bukan pemantauan job langsung. |

## Standar dan metodologi

Unit observasi adalah satu deteksi satelit dalam umpan BMKG untuk Berau. Dimensi deduplikasi adalah tanggal, waktu, lintang, bujur, serta satelit yang diseragamkan. Beberapa piksel atau satelit dapat mewakili fenomena yang sama. Kategori sumber menghasilkan 282 rendah, 5.406 sedang dan 379 tinggi. Tingkat kepercayaan tidak menyatakan probabilitas kebakaran. Perubahan jumlah dipengaruhi lintasan, tutupan awan dan sensor.

CSV menggunakan UTF-8, tanggal ISO, jam WITA sesuai arsip, koordinat derajat desimal. Kecamatan adalah label sumber, kampung dan kecamatan peta hasil pencocokan spasial. Asal NASA pada sebagian baris mengikuti awalan nama satelit di umpan. Kolom instrumen membedakan VIIRS dan MODIS. Penanggung jawab standardisasi dan diseminasi dalam rancangan ini adalah Walidata. Verifikasi nama dan kode wilayah, zona waktu, lisensi, serta penanganan revisi tetap memerlukan konfirmasi produsen.

Untuk bukti SDI dan EPSS, arsipkan versi kode, berkas sumber harian, kamus variabel, daftar anomali dan keputusan koreksi, hasil pemeriksaan, log Actions serta contoh pemanfaatan oleh perangkat daerah. Dokumentasi ini belum membuktikan pemenuhan indikator EPSS. Pemanfaatan umpan satelit berkala dapat didokumentasikan sebagai proses pengolahan data observasi bumi.

## Model dan sumber tambahan

Model LightGBM Poisson dirancang untuk jumlah deteksi NOAA-20 selama tujuh hari berikutnya per kecamatan. Kode memisahkan waktu dengan jeda tujuh hari. Arsip pelatihan FIRMS, cuaca, model dan metrik tidak tersedia dalam basis yang diperiksa. V5 menahan prediksi, menjaga nilai hilang bila cakupan belum diverifikasi dan menolak tanggal prediksi tertinggal. FIRMS memakai maksimal lima hari per permintaan. Open-Meteo memakai data harian wilayah serta retry dan pengecekan nilai hilang. Pemantauan BMKG berdiri sendiri.

Uji historis sederhana mencakup delapan pekan target × 13 kecamatan. Untuk tiap pasangan pekan berurutan, jumlah pekan kedua dibandingkan dengan nol atau jumlah pekan pertama. Jendela dengan hari kosong atau hari terakhir dikeluarkan. MAE masing-masing 20,673 dan 16,327 deteksi per kecamatan per pekan. Seleksi hari dapat membiaskan hasil. Uji semua sensor ini tidak memvalidasi model NOAA-20.

## Hasil pengujian lokal

- Rebuild Python 3.12 dengan pandas 3.0.1 dan alternatif geometri lokal. Hasil CSV bersih cocok dengan versi awal setelah normalisasi akhir baris. Semua pemeriksaan agregat lulus.
- Tujuh pengujian Python lulus. Mencakup tanggal, penolakan input, deduplikasi, retry simulasi, penggabungan berulang di folder sementara, cakupan model dan total snapshot. Sampel terpotong hanya digunakan untuk pengujian terisolasi.
- Chrome 159 melalui Playwright, ukuran 1440 × 1024, 820 × 1060 dan 390 × 844. Tujuh halaman × tiga ukuran, tanpa luapan horizontal dokumen atau galat konsol pada jalur normal. Periksa tangkapan layar dengan awalan lebar dan nomor halaman.
- Uji navigasi, tanggal, filter gabungan, periode, batang, tabel tren, pencarian, pagination, ekspor 1.144 baris Segah, kondisi kosong, mode peta, batas, zoom, klaster dan detail titik lulus. Uji kehilangan snapshot dan percobaan ulang lulus. HTML mandiri juga diuji. Waktu muat HTTP loopback sekitar 204 ms pada satu percobaan, bukan tolok ukur produksi.
- Tiga YAML berhasil diurai. Seluruh skrip Python dikompilasi. Belum ada uji API langsung yang lengkap, pelatihan ulang, uji perangkat fisik, pembaca layar, peramban selain Chrome atau deployment produksi.

## Prioritas lanjutan

1. Sebelum rilis, pastikan hak penggunaan dan redistribusi data serta periksa batas resmi yang dapat dipublikasikan. GADM mensyaratkan izin untuk redistribusi. Jangan menganggap salinan lama sebagai bukti izin. Telaah izin BMKG secara terpisah.
2. Verifikasi lima tanggal kosong dan 423 perbedaan label, lalu gunakan kode referensi wilayah stabil. Evaluasi pemecahan snapshot per tahun ketika waktu muat meningkat.
3. Kumpulkan bukti cakupan FIRMS dan cuaca, pisahkan evaluasi lintas musim, ukur galat terhadap pembanding dan kalibrasi interval sebelum memutuskan rilis model.

## Referensi operasional

[Repositori](https://github.com/andrewyasin/hotspot-berau) · [Situs](https://andrewyasin.github.io/hotspot-berau/) · [BMKG Kaltim](https://kaltim.bmkg.go.id/api/koordinat-hotspot) · [NASA FIRMS](https://firms.modaps.eosdis.nasa.gov/api/area/) · [Ketentuan Open-Meteo dan atribusi CC BY 4.0](https://open-meteo.com/en/terms) · [Lisensi GADM](https://gadm.org/license.html) · [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)
