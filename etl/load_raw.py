"""LOAD - Raw data storage (SQLite).

Data mentah dimuat APA ADANYA (semua kolom bertipe teks) ke tabel raw_*,
ditambah metadata _ingested_at dan _source_file. Tidak ada pembersihan di sini;
semua pembersihan dilakukan di transform.py. Tiap batch = full refresh (idempotent).
"""
import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import config  # noqa: E402

KAL_COLS = {"Date": "date", "Weekday": "weekday", "Holiday (EN)": "holiday_en",
            "Hari Libur (ID)": "hari_libur_id", "Category": "category", "Status": "status"}


def load_harga(con, ts):
    df = pd.read_csv(config.HARGA_CSV, encoding="utf-8-sig", dtype=str)
    df["_source_file"] = config.HARGA_CSV.name
    df["_ingested_at"] = ts
    df.to_sql("raw_harga_pangan", con, if_exists="replace", index=False)
    con.execute("CREATE INDEX IF NOT EXISTS ix_raw_harga ON raw_harga_pangan(tanggal, komoditas_id)")
    return len(df)


def load_kalender(con, ts):
    frames = []
    for f in sorted(config.KALENDER_DIR.glob("indonesia-holidays-*.csv")):
        d = pd.read_csv(f, dtype=str).rename(columns=KAL_COLS)  # rename hanya agar SQL-friendly
        d["_source_file"], d["_ingested_at"] = f.name, ts
        frames.append(d)
    if not frames:
        raise FileNotFoundError("Belum ada CSV kalender. Jalankan etl/extract_kalender.py dulu.")
    df = pd.concat(frames, ignore_index=True)
    df.to_sql("raw_hari_besar", con, if_exists="replace", index=False)
    return len(df)


def load_geo(con, ts):
    g = json.loads(config.GEO_FILE.read_text(encoding="utf-8"))
    rows = [{
        "geo_id": str(f["properties"].get("id")),
        "kode_prov": str(f["properties"].get("KODE_PROV")),
        "provinsi": f["properties"].get("PROVINSI"),
        "geometry_json": json.dumps(f["geometry"], separators=(",", ":")),
        "_source_file": config.GEO_FILE.name,
        "_ingested_at": ts,
    } for f in g["features"]]
    pd.DataFrame(rows).to_sql("raw_geo_provinsi", con, if_exists="replace", index=False)
    return len(rows)


def main():
    config.WAREHOUSE_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().isoformat(timespec="seconds")
    with sqlite3.connect(config.DB_PATH) as con:
        print("raw_harga_pangan :", load_harga(con, ts), "baris")
        print("raw_hari_besar   :", load_kalender(con, ts), "baris")
        print("raw_geo_provinsi :", load_geo(con, ts), "baris")
    print("Raw storage ->", config.DB_PATH)


if __name__ == "__main__":
    main()
