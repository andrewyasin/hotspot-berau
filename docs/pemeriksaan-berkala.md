# Pemeriksaan berkala data titik panas

Gunakan Python 3.11 atau lebih baru dari akar repositori. Pemeriksaan hanya membaca berkas yang tersedia dan tidak menghubungi API. Jalankan setelah perubahan pipeline, saat muncul anomali dan pada penutupan bulan.

```sh
git rev-parse HEAD
python scripts/audit_monitoring.py
python -m unittest discover -s tests -p test_monitoring.py -v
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
