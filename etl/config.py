"""Konfigurasi terpusat untuk pipeline ETL batch harga pangan."""
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# --- folder data ---
RAW_DIR = ROOT / "data" / "raw"
HARGA_DIR = RAW_DIR / "harga"
HARGA_CACHE = HARGA_DIR / "cache"
HARGA_CSV = HARGA_DIR / "pihps_5komoditas_raw.csv"
KALENDER_DIR = RAW_DIR / "kalender"
GEO_DIR = RAW_DIR / "geo"
GEO_FILE = GEO_DIR / "indonesia-38-provinces.geojson"
WAREHOUSE_DIR = ROOT / "data" / "warehouse"
DB_PATH = WAREHOUSE_DIR / "pangan.db"
PROCESSED_DIR = ROOT / "data" / "processed"

# --- parameter extract ---
START_DATE = "2023-01-01"
END_DATE = min(date.today(), date(2026, 12, 31)).isoformat()
YEARS = range(2023, 2027)

# Nama kategori (agregat) di PIHPS yang mau diambil. ID cat_N dicari otomatis dari nama.
KOMODITAS_TARGET = ["Beras", "Cabai Merah", "Bawang Putih", "Telur Ayam", "Bawang Merah"]

GEO_URL = (
    "https://raw.githubusercontent.com/denyherianto/"
    "indonesia-geojson-topojson-maps-with-38-provinces/main/GeoJSON/indonesia-38-provinces.geojson"
)
KALENDER_URL = "https://indonesiakalender.com/downloads/indonesia-holidays-{year}.csv"

# --- parameter transform ---
FFILL_LIMIT_HARI = 7  # isi harga kosong dgn harga terakhir, maksimal selama N hari berturut-turut
