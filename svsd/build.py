"""Load the KuaiRec files into DuckDB and build the tables from the SQL files."""
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = ROOT / "sql"
ORDER = ["videos", "daily", "category", "creators", "cold_start", "root_cause"]


def run_sql(con, name):
    text = (SQL_DIR / f"{name}.sql").read_text()
    for statement in text.split(";"):
        body = "\n".join(line for line in statement.splitlines() if not line.strip().startswith("--"))
        if body.strip():
            con.execute(body)


def source(data_dir, name):
    """A table can be the original csv or a parquet copy of it."""
    data_dir = Path(data_dir)
    for ext in ("parquet", "csv"):
        path = data_dir / f"{name}.{ext}"
        if path.exists():
            return f"read_parquet('{path}')" if ext == "parquet" else f"read_csv_auto('{path}', sample_size=200000)"
    raise FileNotFoundError(f"{name}.csv not found in {data_dir}")


def read_categories(data_dir):
    """Video categories. The file has free text with commas and quotes, so pandas reads it."""
    raw = pd.read_csv(Path(data_dir) / "kuairec_caption_category.csv", engine="python", on_bad_lines="skip",
                      usecols=["video_id", "first_level_category_name"])
    raw["video_id"] = pd.to_numeric(raw.video_id, errors="coerce")
    raw = raw.dropna(subset=["video_id"]).drop_duplicates("video_id")
    raw["video_id"] = raw.video_id.astype("int64")
    names = pd.read_csv(ROOT / "categories_en.csv")
    out = raw.merge(names, left_on="first_level_category_name", right_on="category_zh", how="left")
    out["category"] = out.category.fillna("Unknown")
    return out[["video_id", "category"]]


def connect(data_dir):
    con = duckdb.connect()
    con.execute(f"CREATE VIEW raw_daily AS SELECT * FROM {source(data_dir, 'item_daily_features')}")
    con.register("raw_categories", read_categories(data_dir))
    return con


def build_from_frames(daily, categories):
    """Build from two data frames with the columns of the original files (used by the tests)."""
    con = duckdb.connect()
    con.register("raw_daily", daily)
    con.register("raw_categories", categories)
    for name in ORDER:
        run_sql(con, name)
    return con


def build(data_dir):
    con = connect(data_dir)
    for name in ORDER:
        run_sql(con, name)
    return con
