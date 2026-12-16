"""Build data/real/posts.csv from the collected Excel workbook.

Usage:  python src/prepare_real_data.py path/to/Hypergamy_Real_Data_TikTok_Instagram.xlsx

Reads the sheet "Объединённые данные" (the curated analysis table; the other sheets are archives,
candidates for manual review or duplicates and must not be added to it) and writes a minimal,
privacy-conscious CSV: metrics, dates, hashtags, topic and URL. Captions and creator handles are NOT
copied to the public repository.  The workbook itself is not part of the repository.
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "real" / "posts.csv"
SHEET = "Объединённые данные"


def build(xlsx_path: Path) -> pd.DataFrame:
    raw = pd.read_excel(xlsx_path, sheet_name=SHEET)
    df = pd.DataFrame({
        "platform": raw["Platform"],
        "url": raw["Video URL"],
        "published_date": pd.to_datetime(raw["Published Date"]).dt.date,
        "collected_at": pd.to_datetime(raw["Collected At"]).dt.date,
        "views": raw["Views"],
        "likes": raw["Likes"],
        "comments": raw["Comments"],
        "shares": raw["Shares"],
        "hashtags": raw["Hashtags"],
        "topic": raw["Topic"],
        "search_query": raw["Search Query"],
    })
    df["age_days"] = (pd.to_datetime(df["collected_at"]) - pd.to_datetime(df["published_date"])).dt.days
    prefix = df["platform"].map({"TikTok": "tt", "Instagram": "ig"})
    df.insert(0, "post_id", [f"{p}{i:03d}" for i, p in enumerate(prefix, start=1)])
    if df["url"].duplicated().any():
        raise ValueError("duplicate URLs in the analysis table")
    return df


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    out = build(Path(sys.argv[1]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"[prepare_real_data] {len(out)} posts -> {OUT}")
