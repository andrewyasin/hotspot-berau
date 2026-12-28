"""Rebuild monthly evidence from the validated snapshot, without calling external services."""
import calendar
import csv
import json
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from statistics import median

if __package__:
    from .audit_monitoring import audit, DISTRICTS
else:
    from audit_monitoring import audit, DISTRICTS


def save(path, content):
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(content, encoding="utf-8")
    temp.replace(path)


def summarize(month, records, archived, today):
    first = date.fromisoformat(month + "-01")
    length = calendar.monthrange(first.year, first.month)[1]
    dates = {(first + timedelta(days=i)).isoformat() for i in range(length)}
    observed = dates & archived
    due = {t for t in dates if t <= today}
    absent = sorted(due - observed)
    active = {r["tanggal"] for r in records}
    if not active <= observed:
        raise ValueError("Deteksi tanpa arsip")
    state = "Berjalan" if max(dates) >= today else "Bulan lampau"
    coverage = "lengkap menurut tanggal" if dates == observed else "parsial"
    totals = Counter(r["kecamatan"] for r in records)
    levels = Counter(r["level"] for r in records)
    mapped = [r for r in records if r["kecamatan_peta"]]
    return dict(bulan=month, status=f"{state}, arsip {coverage}", hari_kalender=length,
                hari_berarsip=len(observed), tanggal_tanpa_arsip=absent,
                tanggal_arsip_nol=sorted(observed-active), hari_aktif=len(active),
                deteksi=len(records), tinggi=levels["Tinggi"], sedang=levels["Sedang"],
                rendah=levels["Rendah"], kecamatan_aktif=len(totals),
                per_kecamatan={k: totals[k] for k in sorted(DISTRICTS)},
                tanpa_kampung=sum(not r["desa"].strip() for r in records),
                terpetakan=len(mapped),
                beda_kecamatan=sum(r["kecamatan"] != r["kecamatan_peta"] for r in mapped),
                nilai_rekap_diperiksa=len(observed)*len(DISTRICTS)*4)


def markdown(r):
    def dates(key):
        return ", ".join(r[key]) or "tidak ada"

    table = "\n".join(f"| {k} | {n} |" for k, n in r["per_kecamatan"].items())
    return f"""# Pemantauan titik panas Berau · {r['bulan']}

**{r['status']}** · {r['hari_berarsip']} dari {r['hari_kalender']} tanggal kalender berarsip.

| Ukuran | Hasil |
| --- | ---: |
| Deteksi satelit | {r['deteksi']} |
| Kepercayaan tinggi | {r['tinggi']} |
| Sedang | {r['sedang']} |
| Rendah | {r['rendah']} |
| Kecamatan dengan deteksi | {r['kecamatan_aktif']} dari 13 |
| Hari dengan deteksi | {r['hari_aktif']} |
| Nilai rekap yang cocok dengan detail | {r['nilai_rekap_diperiksa']} |

## Pemeriksaan lanjutan

- Tanggal tanpa arsip sampai tanggal pengambilan WITA termasuk masa sebelum cakupan awal — {dates('tanggal_tanpa_arsip')}.
- Tanggal berarsip dengan nol deteksi — {dates('tanggal_arsip_nol')}.
- Tanpa label kampung / kelurahan — {r['tanpa_kampung']} deteksi.
- Perbedaan kecamatan sumber dan peta — {r['beda_kecamatan']} dari {r['terpetakan']} deteksi dengan kecamatan peta.

Telaah hari kosong dengan sumber dan lokasi berbeda dengan pengampu geospasial. Arsip harian tidak menjamin seluruh lintasan satelit terekam. Tingkat kepercayaan menunjukkan keyakinan algoritme, bukan suhu. Perubahan sensor dapat memengaruhi perbandingan periode.

## Deteksi menurut kecamatan sumber

| Kecamatan | Deteksi pada tanggal berarsip |
| --- | ---: |
{table}

Sumber data BMKG Kalimantan Timur. Peta GADM bersifat indikatif. Deteksi berulang dapat terjadi. Kebakaran perlu verifikasi lapangan.

Laporan otomatis ini perlu ditinjau. Simpan bukti penggunaan, keputusan, penanggung jawab dan hasil tindak lanjut secara terpisah.
"""


def generate(data, days):
    qa = audit(data)
    start = date.fromisoformat(qa["periode"]["mulai"])
    end = date.fromisoformat(qa["periode"]["akhir"])
    calendar_days = {(start + timedelta(days=i)).isoformat() for i in range((end-start).days+1)}
    archived = set(days)
    if archived != calendar_days - set(qa["tanpa_arsip"]):
        raise ValueError("Daftar berkas arsip dan quality.json berbeda")
    fetched = datetime.fromisoformat(qa["scrapedAt"]).astimezone(timezone(timedelta(hours=8)))
    today = fetched.date().isoformat()
    if end.isoformat() > today or qa["tanggal_sumber"] != end.isoformat():
        raise ValueError("Tanggal sumber, arsip atau pengambilan tidak konsisten")
    groups = defaultdict(list)
    with (data / "clean/hotspot_bmkg.csv").open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            groups[r["tanggal"][:7]].append(r)
    reports = [summarize(m, groups[m], archived, today)
               for m in sorted({t[:7] for t in calendar_days})]
    folder = data / "evaluasi"
    folder.mkdir(exist_ok=True)
    log = folder / "pengambilan.json"
    samples = json.loads(log.read_text(encoding="utf8")) if log.exists() else {}
    samples[qa["scrapedAt"]] = {k: qa[k] for k in ("tanggal_sumber", "updatedAt", "jeda_detik")}
    valid = sorted(s["jeda_detik"] for s in samples.values()
                   if s["jeda_detik"] is not None and s["jeda_detik"] >= 0)
    stats = dict(sampel_tercatat=len(samples), sampel_jeda_valid=len(valid),
                 median_detik=median(valid) if valid else None,
                 p95_detik=valid[(95*len(valid)-1)//100] if valid else None)
    def write(name, obj):
        save(folder / name, json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    for report in reports:
        save(folder / (report["bulan"] + ".md"), markdown(report))
    write("pengambilan.json", samples)
    write("rekap.json", dict(audit=qa, bulanan=reports, jeda_api_ke_pengambilan=stats))
    print("Evaluasi bulanan", len(reports), "bulan.", qa["catatan"])
