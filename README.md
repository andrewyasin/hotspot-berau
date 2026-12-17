# Monitor Titik Panas Kabupaten Berau

Dashboard publik titik panas (hotspot) Kabupaten Berau: pemantauan hampir realtime dari data satelit BMKG Kaltim, ditambah lapisan prediksi risiko 7 hari per kecamatan. Statis (GitHub Pages), diperbarui otomatis oleh GitHub Actions, gratis.

Live: https://andrewyasin.github.io/hotspot-berau/

## Dua lapisan

| Lapisan | Sumber | Isi | Status |
|---|---|---|---|
| Pemantauan | BMKG Kaltim (`/api/koordinat-hotspot`) | peta, tren harian, per kecamatan, kualitas data | aktif, 3x sehari |
| Prediksi | NASA FIRMS VIIRS NOAA-20 + Open-Meteo | perkiraan jumlah titik 7 hari ke depan per kecamatan, evaluasi model | aktif setelah langkah di bawah |

Dua sumber dipakai karena arsip repo ini baru dimulai 4 Sep 2026 (belum mencakup musim kemarau tahun-tahun lalu), sedangkan model butuh riwayat bertahun-tahun, yang disediakan arsip FIRMS. Model sengaja hanya memakai **NOAA-20**: di feed BMKG, SNPP berhenti muncul sejak 2 Nov 2026 dan NOAA-21 baru muncul, sehingga menghitung gabungan satelit membuat deret harian tidak sebanding.

## Struktur

```
scripts/
  common.py          path + normalisasi nama kecamatan/satelit/tingkat
  scrape.py          BMKG -> data/latest.json, data/history/<tgl>.json (digabung, tidak ditimpa)
  build.py           arsip -> data/clean, data/mart, data/history.json, data/quality.json
  checks.py          pemeriksaan kualitas; gagal = tidak dipublikasikan
  geo.py             pemberian nama kecamatan pada koordinat (shapely)
  prepare_boundary.py  sekali jalan: batas desa/kecamatan/kabupaten dari berkas desa format GADM
  firms.py           arsip FIRMS NOAA-20 (live + backfill)
  weather.py         cuaca harian Open-Meteo per kecamatan
  features.py        deret harian + fitur
  model.py           latih + evaluasi -> models/, data/model/metrics.json
  predict.py         prediksi -> data/prediksi.json, data/log/prediksi_log.csv
data/
  history/           arsip mentah BMKG per hari
  boundary/          batas kabupaten, kecamatan, kampung/kelurahan (GeoJSON)
  clean/ mart/       data bersih dan mart (dibangun ulang dari arsip)
  quality.json       laporan kualitas yang tampil di dashboard
index.html           dashboard (Leaflet + Chart.js)
.github/workflows/   scrape.yml (3x/hari), analitik.yml (harian, prediksi)
```

## Menjalankan lapisan pemantauan

```bash
pip install pandas shapely
python scripts/scrape.py          # ambil data BMKG; uji offline: python scripts/scrape.py scripts/sample_response.json
python scripts/build.py && python scripts/checks.py
```

## Mengaktifkan lapisan prediksi

Dikerjakan sekali di komputer lokal, lalu di-push.

1. `pip install -r requirements.txt`
2. **Batas kecamatan** sudah tersedia di `data/boundary/` (lihat "Batas wilayah"), tidak perlu diunduh lagi.
3. **Kunci FIRMS** gratis: https://firms.modaps.eosdis.nasa.gov/api/map_key → `export FIRMS_MAP_KEY=...`
4. **Riwayat.** Cek rentang tersedia: `python scripts/firms.py avail`, lalu
   ```bash
   python scripts/firms.py backfill SP  2019-01-01 <akhir_SP>
   python scripts/firms.py backfill NRT <akhir_SP+1> <hari_ini>
   python scripts/weather.py
   ```
5. `python scripts/model.py` → baca tabel metrik dengan jujur (lihat di bawah), lalu `python scripts/predict.py`.
6. Commit `data/`, `models/`; tambahkan secret `FIRMS_MAP_KEY` di GitHub (Settings → Secrets → Actions). Workflow `analitik.yml` lalu berjalan harian pukul 05.30 WITA. Latih ulang manual tiap 1–3 bulan lewat tombol *Run workflow* (centang `latih`).

### Membaca hasil model

Model hanya layak diklaim berguna jika MAE dan Poisson deviance lebih baik dari **ketiga** pembanding dan PR-AUC lebih tinggi dari persistensi/klimatologi. Hotspot sangat musiman, jadi model yang hanya "membaca kalender" bisa tampak bagus; itulah gunanya pembanding klimatologi. Jika selisihnya kecil, laporkan apa adanya. Dashboard menuliskan kesimpulan ini secara otomatis dari angka metrik.

## Batas wilayah

Peta menampilkan tiga tingkat batas: kabupaten, kecamatan (13), dan kampung/kelurahan (109 poligon), dengan isi warna kampung/kelurahan menurut jumlah titik hari ini. API BMKG hanya memberi nama kabupaten dan kecamatan, jadi nama kampung/kelurahan pada titik dihitung di sini dengan mencocokkan koordinat ke poligon (`scripts/geo.py`).

- Sumber: GADM (via [indonesia-geojson-archive](https://github.com/fahadh4ilyas/indonesia-geojson-archive), MIT untuk pembungkusnya; data tetap berlisensi GADM, non-komersial, wajib atribusi). Poligon kecamatan dan kabupaten digabung dari poligon desa agar ketiganya bersarang rapi.
- Kualitas: batas ini generalisasi (sekitar 25 titik per desa), bukan batas administrasi resmi. Pada data 67 hari, label kecamatan BMKG sama dengan peta hanya 93,1% (selisih di tepi wilayah), dan 26 titik jatuh di luar batas (garis pantai). Nama kampung/kelurahan pada titik dekat batas adalah perkiraan. Data ini tidak membedakan desa/kampung dan kelurahan, dan jumlah poligon (109) perlu dicocokkan dengan daftar resmi terbaru Pemkab Berau.
- Mengganti dengan batas resmi (BIG/Bappeda/Pemprov Kaltim): siapkan GeoJSON dengan properti yang sama (`desa`, `kecamatan` huruf besar, `lat`, `lon` untuk label), timpa tiga berkas di `data/boundary/` atau jalankan ulang `prepare_boundary.py` pada sumber format GADM, lalu `python scripts/build.py`.
- Hasil per kampung/kelurahan: `data/mart/ringkas_desa.csv` dan kolom `desa` pada `data/clean/hotspot_bmkg.csv`.

## Catatan data (temuan audit)

- Nama kecamatan tidak seragam di sumber (`Pulau Derawan` vs `PULAU DERAWAN`) sehingga hitungan terpecah; kini diseragamkan di `build.py`.
- Nama satelit bercampur (`SNPP` vs `NASA-SNPP`); awalan `NASA-` hanya penanda sumber.
- 17–18 Sep 2026 feed bertukar ke format NASA (skala confidence 0–100); tingkat kepercayaan memakai kolom `level`.
- SNPP hilang sejak 2 Nov 2026 dan NOAA-21 muncul: jumlah harian sebelum/sesudahnya tidak sebanding.
- 16 Sep 2026 tercatat 0 titik di tengah musim kering; perlu diverifikasi sebagai kemungkinan celah sumber.
- Arsip harian dahulu ditimpa tiap scrape; kini digabung agar titik yang sudah terekam tidak hilang.
- Zona waktu kolom `waktu` tampak WITA (jam lintasan VIIRS dan Aqua cocok); belum dikonfirmasi oleh dokumentasi BMKG.

## Batasan

Titik panas satelit adalah indikasi anomali suhu permukaan, bukan konfirmasi kebakaran. Prediksi adalah perkiraan statistik jumlah **deteksi satelit**, bukan prediksi kebakaran; awan, asap tebal, dan hanya dua lintasan NOAA-20 per hari membuat deteksi tidak lengkap. Cuaca diambil pada satu titik per kecamatan. Verifikasi lapangan tetap kewenangan BPBD/Manggala Agni.

## Deploy

1. Push ke GitHub, aktifkan Pages (branch `main`, root).
2. Settings → Actions → General → Workflow permissions → *Read and write*.
3. Jalankan `scrape.yml` sekali secara manual.
