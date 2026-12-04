# ETL Batch Harga Pangan Indonesia

Pipeline batch untuk mengumpulkan, menyimpan, dan membersihkan data harga pangan harian
Indonesia, lalu menggabungkannya dengan kalender hari libur dan peta provinsi.

**Alur:** Extract (Python) → Raw data storage (SQLite) → Transform (cleaning, deduplikasi,
standardisasi, handling missing value, normalisasi, join).

| | |
|---|---|
| Komoditas | Beras, Cabai Merah, Bawang Putih, Telur Ayam, Bawang Merah (kategori agregat PIHPS) |
| Cakupan | Pasar tradisional, harian, 34 provinsi + agregat nasional |
| Periode | 2 Januari 2023 – 4 Desember 2026 |
| Data mentah | 179.375 baris (hanya hari kerja) |
| Data akhir | 250.775 baris × 28 kolom (`mart_harga_pangan`, termasuk akhir pekan) |

## Sumber data

| Sumber | Isi | Tautan |
|---|---|---|
| PIHPS Nasional, Bank Indonesia | Harga pangan harian | https://www.bi.go.id/hargapangan/TabelHarga/PasarTradisionalKomoditas |
| IndonesiaKalender | Hari libur nasional & cuti bersama 2023–2026 | https://indonesiakalender.com/download |
| denyherianto (GitHub) | GeoJSON 38 provinsi (CC BY 4.0) | https://github.com/denyherianto/indonesia-geojson-topojson-maps-with-38-provinces |

## Struktur folder

```
pangan-etl/
├── etl/
│   ├── config.py            # parameter terpusat (periode, komoditas, path)
│   ├── pihps_scraper.py     # scraper PIHPS milik tim (tidak diubah)
│   ├── extract_harga.py     # EXTRACT: harga PIHPS (cari ID kategori otomatis dari nama)
│   ├── extract_kalender.py  # EXTRACT: kalender libur
│   ├── extract_geo.py       # EXTRACT: GeoJSON provinsi
│   ├── load_raw.py          # LOAD: semua data mentah -> SQLite
│   ├── transform.py         # TRANSFORM: raw_* -> tabel bersih
│   └── run_pipeline.py      # menjalankan semua tahap berurutan
├── data/
│   ├── raw/                 # hasil extract (CSV harga ikut di repo; cache/ tidak)
│   ├── warehouse/pangan.db  # raw storage + tabel hasil transform (tidak di repo)
│   └── processed/           # hasil transform dalam CSV
└── requirements.txt
```

## Cara menjalankan

```bash
pip install -r requirements.txt

# Opsi A: semuanya sekaligus (termasuk scraping ±15 menit)
python etl/run_pipeline.py

# Opsi B: pakai CSV harga yang sudah ada di repo (tanpa scraping ulang)
python etl/extract_kalender.py
python etl/extract_geo.py
python etl/load_raw.py
python etl/transform.py
```

Catatan:
- `python etl/extract_harga.py --dry-run` menampilkan pemetaan nama komoditas → ID PIHPS tanpa scraping.
- Jika timeout, pakai `python etl/extract_harga.py --chunk month`. Hasil per chunk di-cache di
  `data/raw/harga/cache/`, jadi proses yang terputus bisa dilanjutkan.
- Untuk memperbarui data hingga tanggal terbaru, hapus cache file tahun berjalan
  (`*_20260101.csv`) lalu jalankan ulang `extract_harga.py`.
- `data/processed/mart_harga_pangan.csv` (±50 MB) **tidak ikut di repo**. Buat dengan `python etl/transform.py`.

## Raw data storage (`data/warehouse/pangan.db`)

| Tabel | Isi | Baris |
|---|---|---|
| `raw_harga_pangan` | CSV PIHPS apa adanya + `_source_file`, `_ingested_at` | 179.375 |
| `raw_hari_besar` | Kalender libur 2023–2026 | 106 |
| `raw_geo_provinsi` | Provinsi dan geometri (JSON) | 38 |

## Hasil transform

| Tabel | Isi | Baris |
|---|---|---|
| `fact_harga_harian` | Harga per tanggal × komoditas × provinsi | 250.775 |
| `dim_komoditas` | Komoditas, kategori, satuan | 5 |
| `dim_provinsi` | Provinsi + `geo_id`, penanda ada/tidaknya data harga & geometri | 38 |
| `dim_tanggal` | Kalender lengkap + hari libur + jarak ke libur | 1.433 |
| `mart_harga_pangan` | Join semua tabel di atas | 250.775 |
| `quality_report.json` | Ringkasan kualitas data | – |

### Tahapan transform

| Tahap | Yang dilakukan |
|---|---|
| Cleaning | Rapikan teks, ubah tipe data, harga ≤ 0 dijadikan kosong |
| Deduplikasi | Kunci `tanggal + komoditas + provinsi` (hasil: 0 duplikat) |
| Standardisasi | Nama provinsi disamakan dengan GeoJSON (mis. `DI Yogyakarta` → `Daerah Istimewa Yogyakarta`), `Semua Provinsi` → `Nasional` |
| Missing value | Kalender dilengkapi sampai akhir pekan; harga kosong diisi harga terakhir maksimal 7 hari (forward-fill), ditandai di `jenis_data` |
| Normalisasi | `harga_minmax` dan `harga_zscore` per komoditas × provinsi |
| Join | Fakta + komoditas + kalender (hari libur) + provinsi (`geo_id`) |

### Kamus kolom `mart_harga_pangan`

| Kolom | Keterangan |
|---|---|
| `tanggal`, `tahun`, `bulan`, `hari_dalam_bulan`, `minggu_ke`, `nama_hari` | Atribut tanggal |
| `komoditas_id`, `komoditas`, `kategori`, `satuan` | Komoditas (`cat_1` Beras, `cat_4` Telur Ayam, `cat_5` Bawang Merah, `cat_6` Bawang Putih, `cat_7` Cabai Merah) |
| `provinsi` | Nama provinsi, atau `Nasional` untuk agregat |
| `harga` | Harga setelah imputasi |
| `harga_asli` | Harga dari BI (kosong jika tidak tercatat) |
| `jenis_data` | `asli`, `imputasi_akhir_pekan`, atau `imputasi_hari_kerja` |
| `is_imputed` | `True` jika harga hasil imputasi |
| `harga_minmax`, `harga_zscore` | Hasil normalisasi |
| `perubahan_harian_pct` | % perubahan dari hari sebelumnya (kosong di hari imputasi) |
| `is_weekend`, `is_libur_nasional`, `is_cuti_bersama`, `is_hari_libur`, `is_hari_non_kerja`, `nama_libur` | Informasi kalender |
| `hari_ke_libur_berikutnya`, `hari_sejak_libur_terakhir` | Jarak ke libur nasional terdekat (hari) |
| `geo_id`, `kode_prov` | Kunci join ke GeoJSON (kosong untuk `Nasional`) |

## Kualitas data

| Pemeriksaan | Hasil |
|---|---|
| Data asli dari BI | 177.735 baris (±70,9%) |
| Akhir pekan diisi harga Jumat | 71.400 baris (±28,5%) |
| Hari kerja kosong yang diimputasi | 1.640 baris (±0,65%) |
| Hari kerja kosong sebelum imputasi | 0,91% |
| Harga yang masih kosong setelah imputasi | 0 |
| Duplikat / harga tidak valid | 0 / 0 |
| Verifikasi sampel | Beras 2 Jan 2023: Nasional 12.650, Aceh 11.400 (cocok dengan CSV hasil scraping awal) |

Dari 1.640 hari kerja yang kosong, 1.005 jatuh di hari libur nasional/cuti bersama. Sisanya (635)
menumpuk di beberapa provinsi: Kepulauan Riau (105), Sumatera Barat (85), Kalimantan Utara (75),
Kalimantan Barat (70), Maluku (60), Bengkulu (50), Kalimantan Selatan (30), dan Maluku Utara (30).
Angkanya kelipatan 5, artinya provinsi tersebut tidak melapor di hari yang sama untuk kelima komoditas.

## Catatan penting untuk pengguna data

1. **Akhir pekan bukan data asli.** PIHPS hanya mencatat hari kerja. Untuk analisis murni, filter `jenis_data == 'asli'`.
2. **Jangan campur `Nasional` dengan provinsi.** Saat menjumlah/merata-rata antar provinsi, filter `provinsi != 'Nasional'`.
3. **Empat provinsi tidak punya data harga:** Papua Tengah, Papua Selatan, Papua Pegunungan, Papua Barat Daya
   (PIHPS hanya memuat 34 provinsi, GeoJSON 38). Data "Papua" dan "Papua Barat" di PIHPS kemungkinan masih mengikuti
   pembagian wilayah lama, sehingga tidak persis sama dengan batas pada peta.
4. **`KODE_PROV` di GeoJSON tidak unik** untuk Papua (91, 92). Gunakan `geo_id` (mis. `91-A`) sebagai kunci join.
5. **Baca `geo_id` dan `kode_prov` sebagai teks:**
   ```python
   import pandas as pd
   df = pd.read_csv("data/processed/mart_harga_pangan.csv",
                    dtype={"geo_id": str, "kode_prov": str}, parse_dates=["tanggal"])
   ```
6. **Normalisasi memakai seluruh periode 2023–2026.** Untuk model prediksi, hitung ulang hanya dari data latih agar
   tidak terjadi kebocoran data dari masa depan.
7. **Komoditas berupa kategori agregat** (mis. Beras = gabungan semua kualitas beras), bukan per jenis.
8. **Satuan `Rp/kg` diasumsikan** di `dim_komoditas` dan belum diverifikasi ke halaman PIHPS.
9. Provinsi dengan banyak data imputasi (daftar di atas) sebaiknya dibaca lebih hati-hati.

## Ide lanjutan

- Tren harga per komoditas dan provinsi; perbandingan antar provinsi.
- Efek hari besar: bandingkan harga pada `hari_ke_libur_berikutnya` kecil (menjelang libur) dengan hari biasa.
- Peta koroplet harga rata-rata per provinsi (join `geo_id` ke GeoJSON).
- Menambah komoditas (PIHPS punya 21 komoditas) atau level kota/pasar.

## Lisensi & atribusi

Data harga: Bank Indonesia (PIHPS Nasional). Kalender: IndonesiaKalender.com.
Peta: denyherianto, CC BY 4.0. Kode pada repo ini untuk keperluan tugas Big Data.