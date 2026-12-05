"""Write a small made-up data set with the columns the code uses, to try it without the real files.

    python make_synthetic.py            (writes data_synthetic/)
    python run_all.py data_synthetic
"""
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent / "data_synthetic"
CATEGORIES = ["民生资讯", "时尚", "喜剧", "美食", "情感", "宠物"]


def make(n_videos=1500, n_days=45, seed=7):
    rng = np.random.default_rng(seed)
    start = pd.Timestamp("2020-07-05")
    rows, cats = [], []
    for v in range(n_videos):
        # fewer uploads in days 25 to 32, so that the file has a fall to explain
        while True:
            up = int(rng.integers(-5, n_days - 1))
            if not (25 <= up <= 32) or rng.random() < 0.15:
                break
        length = float(rng.choice([5, 9, 15, 30, 60], p=[0.3, 0.4, 0.15, 0.1, 0.05]) * 1000)
        size = rng.lognormal(8, 2)
        cat = rng.choice(CATEGORIES)
        cats.append({"video_id": v, "first_level_category_name": cat})
        for day in range(max(up, 0), n_days):
            age = day - up
            shows = int(size * (0.5 if age == 0 else 1.0 / age ** 0.9) * rng.lognormal(0, 0.3))
            if shows <= 0:
                continue
            plays = shows
            seconds = plays * min(length / 1000, 12 + rng.normal(0, 1)) * 1.2
            rows.append({
                "video_id": v, "date": int((start + pd.Timedelta(days=day)).strftime("%Y%m%d")),
                "author_id": v // 2 if v % 7 == 0 else 10000 + v, "video_type": "NORMAL" if v % 200 else "AD",
                "upload_dt": (start + pd.Timedelta(days=up)).date(), "upload_type": "ShortImport",
                "video_duration": length, "show_cnt": shows, "play_cnt": plays,
                "play_duration": int(seconds * 1000), "complete_play_cnt": int(plays * 0.5),
                "long_time_play_cnt": int(plays * 0.5), "short_time_play_cnt": int(plays * 0.2),
                "like_cnt": int(rng.binomial(shows, 0.03)), "follow_cnt": int(rng.binomial(shows, 0.003)),
                "share_cnt": int(rng.binomial(shows, 0.001)), "comment_cnt": int(rng.binomial(shows, 0.002)),
            })
    return pd.DataFrame(rows), pd.DataFrame(cats)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    daily, cats = make()
    daily.to_csv(OUT / "item_daily_features.csv", index=False)
    cats.to_csv(OUT / "kuairec_caption_category.csv", index=False)
    print(f"wrote {len(daily):,} rows for {daily.video_id.nunique():,} videos to {OUT}")
