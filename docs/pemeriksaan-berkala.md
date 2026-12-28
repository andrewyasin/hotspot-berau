# Pemeriksaan berkala data titik panas

Gunakan Python 3.11 atau lebih baru dari akar repositori. Perintah audit berikut hanya membaca berkas yang tersedia dan tidak menghubungi API. Jalankan setelah perubahan pipeline, saat muncul anomali dan pada penutupan bulan.

```sh
git rev-parse HEAD
python scripts/audit_monitoring.py
python -m unittest discover -s tests -p "test_mon*.py" -v
```

Simpan SHA, tanggal pemeriksaan, hasil JSON, status proses dan log pengujian bersama catatan reviu. Arsipkan keluaran ke nama unik per periode. Perintah yang gagal dapat meninggalkan berkas kosong jika keluarannya dialihkan ke berkas.

## Interpretasi

- Grid wajib mencakup 13 kecamatan untuk setiap tanggal yang tercatat berarsip di quality.json. Periksa sendiri daftar berkas history bila ada koreksi atau kesenjangan. Skrip ini tidak memeriksa isi asli sensor.
- Empat hitungan tiap kombinasi wilayah dan tanggal harus sama dengan detail, yaitu semua deteksi, kategori tinggi, VIIRS dan NOAA20. Ketidaksesuaian menghentikan skrip dengan kode keluar bukan nol. Periksa input, perbaiki di branch pengembangan lalu ulangi build dan validasi. Pertahankan arsip asli.
- Catatan tanggal kosong atau beda label wilayah perlu pemeriksaan manual meskipun hitungan cocok. Cocokkan koordinat dan versi batas dengan pengampu geospasial. Jangan mengubah kecamatan sumber hanya untuk menyamakan hasil peta.
- Jeda dihitung dari updatedAt ke scrapedAt pada satu respons terakhir. Ambang tinjauan enam jam mengikuti interval nominal pengambilan. Jeda tidak mengukur umur kejadian, kesegaran tampilan Google maupun rata-rata periode. Catat juga waktu pemeriksaan, tanggal sumber, waktu tampil, kegagalan dan hari tanpa arsip.
- Cocokkan ekspor dashboard untuk rentang yang sama. Bandingkan jumlah baris, jumlah kategori tinggi, tanggal unik dan kecamatan unik. Simpan keputusan, penanggung jawab, tenggat, hasil uji ulang dan bukti penggunaan.

## Contoh pemeriksaan historis

Pada [versi data 28 Desember 2026](https://github.com/andrewyasin/hotspot-berau/tree/c6a1365d6dcbcdbebb5ffdccc2b293e0bd45794f/data), 6.085 deteksi pada 4 September–27 Desember mencakup 107 dari 115 tanggal. Seluruh 5.980 hitungan sesuai. Ada 29 titik tanpa label kampung dan 423 perbedaan kecamatan di antara 6.056 titik terpetakan. Status hari kosong dan ketepatan spasial memerlukan klarifikasi. Hasil pemeriksaan ini tidak membuktikan kelengkapan lintasan satelit atau kejadian kebakaran.

## Laporan otomatis setiap siklus publikasi

Setelah penggabungan ke main, workflow pengambilan yang sudah ada menjalankan `python scripts/publish.py` setelah validasi. Tahap ini memeriksa ulang data bersih dan rekap, lalu menulis laporan sebelum mengganti snapshot. Jika rekonsiliasi gagal, proses berhenti sebelum commit data. Tidak ada permintaan tambahan ke API.

- `data/evaluasi/YYYY-MM.md` merangkum satu bulan kalender. Buka file di GitHub untuk membaca hasilnya. Versi terbaru dihitung ulang dari arsip agar koreksi ikut tercatat. Gunakan riwayat commit untuk melihat versi terdahulu.
- `data/evaluasi/rekap.json` menyimpan ringkasan audit, keterangan cakupan, angka bulanan, jumlah sampel jeda yang valid, median dan persentil ke-95 dengan metode peringkat terdekat ke atas.
- `data/evaluasi/pengambilan.json` menyimpan satu catatan per waktu pengambilan yang berhasil diproses sejak fitur aktif. Pengulangan snapshot yang sama tidak menambah jumlah sampel. Nilai waktu API yang kosong atau tanpa zona waktu menghasilkan jeda kosong. Jeda negatif dan kosong tidak masuk ringkasan waktu.
- Statistik jeda mencakup seluruh sampel tersimpan. Kegagalan sebelum commit tetap harus ditelusuri dari log Actions. Jumlah sampel tidak menyatakan tingkat keberhasilan jadwal. Jangan menafsirkan satu sampel sebagai kinerja rutin atau waktu sampai dashboard publik diperbarui.

Gunakan direktori kerja terpisah untuk menguji pembuatan laporan. Perintah ini menulis ulang hasil olahan dan snapshot lokal.

```sh
python scripts/checks.py
python scripts/publish.py
```

Status bulan mengikuti tanggal pengambilan dalam WITA. Tanggal sebelum awal pengamatan pada bulan pertama dapat muncul sebagai tanggal tanpa arsip. Saat memeriksa layanan, pisahkan masa sebelum cakupan dari kegagalan terjadwal. Hari berjalan masih dapat berubah. Laporan membentang dari bulan arsip pertama hingga bulan arsip terakhir.

## Hasil uji dengan data 28 Desember 2026

[Versi input](https://github.com/andrewyasin/hotspot-berau/tree/e1dfee8c5d200facc0b92dc74a7739d62796ae00/data) diambil pukul 11.06 WITA. Pengujian memakai daftar tanggal dari history.json, rekap harian, kualitas, respons terakhir dan CSV bersih. Pengujian ini tidak memeriksa isi setiap berkas mentah.

| Bulan | Tanggal berarsip / kalender | Hari aktif | Deteksi | Tinggi | Kecamatan aktif | Nilai rekap cocok |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2026-09 | 27/30 | 26 | 4448 | 301 | 12 | 1404 |
| 2026-10 | 31/31 | 31 | 1071 | 61 | 11 | 1612 |
| 2026-11 | 30/30 | 28 | 427 | 16 | 11 | 1560 |
| 2026-12 | 28/31 | 22 | 139 | 1 | 11 | 1456 |

September dimulai pada tanggal 4. Desember masih berjalan. Seluruh 6.032 nilai rekap cocok. Sebanyak 29 deteksi belum memiliki label kampung dan 423 label kecamatan berbeda dari peta. Perubahan cakupan sensor membatasi perbandingan antarbulan. Hindari menyimpulkan perubahan risiko kebakaran dari angka mentah.

## Catatan reviu bulanan

Salin tabel ini ke penyimpanan internal untuk setiap periode. Isi hanya dari pelaksanaan yang benar-benar terjadi. Hindari mengunggah identitas personal, catatan rapat internal atau kredensial ke repositori publik.

| Bukti | Isi yang dicatat |
| --- | --- |
| Identitas | Bulan, tanggal pemeriksaan, peran peninjau, SHA data dan URL proses |
| Mutu | Anomali, tanggal kosong, penyebab yang telah dikonfirmasi, hasil perbandingan dengan dashboard |
| Penggunaan | Unit pengguna, tujuan, angka yang digunakan, keputusan dan rujukan dokumen |
| Reviu bersama | Tanggal, pihak yang hadir, masukan Pembina Data Statistik dan lokasi notulen |
| Tindak lanjut | Penanggung jawab, tenggat, hasil sebelum dan sesudah perbaikan, keputusan penutupan |
