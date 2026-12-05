"""Random exposure against the feed, on KuaiRand-Pure.

    python random_exposure.py data_kuairand

Writes results/random_exposure.json, results/feed_by_quality.csv, results/feed_by_length.csv
and figures/random_exposure.png.
"""
import json
import sys
from pathlib import Path

import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from svsd import build

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
FIGURES = HERE / "figures"
FILES = {
    "raw_random": "log_random_4_22_to_5_08_pure",
    "raw_feed": "log_standard_4_22_to_5_08_pure",
    "raw_feed_before": "log_standard_4_08_to_4_21_pure",
    "raw_videos": "video_features_basic_pure",
}
INK, BLUE, PINK, GREY = "#1B1E3C", "#4B4FD9", "#C2185B", "#B4B9CE"


def connect(data_dir):
    con = duckdb.connect()
    for view, name in FILES.items():
        con.execute(f"CREATE VIEW {view} AS SELECT * FROM {build.source(data_dir, name)}")
    return con


def build_tables(con):
    build.run_sql(con, "random_exposure")
    return con


def rank_correlation(a, b):
    return float(pd.Series(a).rank().corr(pd.Series(b).rank()))


def top_share(shows, level):
    s = np.sort(np.asarray(shows, dtype=float))[::-1]
    return float(s[: max(1, int(len(s) * level))].sum() / s.sum())


def split_half_correlation(con, seed=7):
    """How steady is a video's long view rate under random exposure?

    Each video has about 150 random shows. They are split in two halves at random, and the two
    rates are compared across videos. A low value means the rate of a single video is noisy.
    """
    d = con.execute("SELECT video_id, long_view FROM random_shows").df()
    rng = np.random.default_rng(seed)
    d["half"] = rng.integers(0, 2, len(d))
    wide = d.groupby(["video_id", "half"]).long_view.mean().unstack().dropna()
    return rank_correlation(wide[0], wide[1])


def summarise(con):
    df = lambda sql: con.execute(sql).df()
    rates = df("SELECT * FROM exposure_rates").set_index("exposure")
    pool = df("SELECT * FROM pool_videos")
    quality = df("SELECT * FROM feed_by_quality")
    length = df("SELECT * FROM feed_by_length")
    logged = df("SELECT * FROM logged_against_random").iloc[0]
    often = pool[pool.feed_shows >= 50]
    out = {
        "pool_videos": int(len(pool)),
        "random_shows": int(rates.loc["random", "shows"]),
        "feed_shows": int(rates.loc["feed", "shows"]),
        "median_random_shows_per_video": float(pool.random_shows.median()),
        "rates": {k: {"random": float(rates.loc["random", k]), "feed": float(rates.loc["feed", k])}
                  for k in ("click_rate", "long_view_rate", "like_rate")},
        "videos_never_shown_by_feed": float((pool.feed_shows == 0).mean()),
        "feed_top_1_percent_share": top_share(pool.feed_shows, 0.01),
        "feed_top_10_percent_share": top_share(pool.feed_shows, 0.10),
        "feed_share_top_quality_decile": float(quality.feed_share.iloc[-1]),
        "feed_share_bottom_quality_decile": float(quality.feed_share.iloc[0]),
        "rank_correlation_feed_shows_with_random_long_view": rank_correlation(pool.feed_shows, pool.random_long_view),
        "rank_correlation_feed_shows_with_feed_shows_before": rank_correlation(pool.feed_shows, pool.feed_shows_before),
        "split_half_rank_correlation_of_random_long_view": split_half_correlation(con),
        "videos_with_50_feed_shows": int(logged.videos),
        "feed_rate_as_logged": float(logged.feed_rate_as_logged),
        "feed_rate_each_video_counted_once": float(logged.feed_rate_each_video_counted_once),
        "random_rate_same_videos": float(logged.random_rate),
        "median_ratio_logged_over_random": float(logged.median_ratio),
        "rank_correlation_logged_with_random": rank_correlation(often.feed_long_view, often.random_long_view),
    }
    return out, quality, length


def chart(out, quality, path):
    fig, ax = plt.subplots(1, 2, figsize=(10, 4), width_ratios=[1, 1.5])
    names = ["click", "long view"]
    keys = ["click_rate", "long_view_rate"]
    x = np.arange(len(names))
    ax[0].bar(x - 0.2, [100 * out["rates"][k]["random"] for k in keys], width=0.4, color=GREY, label="shown at random")
    ax[0].bar(x + 0.2, [100 * out["rates"][k]["feed"] for k in keys], width=0.4, color=BLUE, label="chosen by the feed")
    for i, k in enumerate(keys):
        ax[0].text(i - 0.2, 100 * out["rates"][k]["random"] + 1, f"{100 * out['rates'][k]['random']:.0f}%", ha="center", fontsize=9, color=INK)
        ax[0].text(i + 0.2, 100 * out["rates"][k]["feed"] + 1, f"{100 * out['rates'][k]['feed']:.0f}%", ha="center", fontsize=9, color=INK)
    ax[0].set_xticks(x)
    ax[0].set_xticklabels(names)
    ax[0].set_ylabel("share of shows, percent")
    ax[0].set_title("The same videos, the same users", fontsize=10)
    ax[0].legend(frameon=False, fontsize=8, loc="upper right")
    ax[1].bar(quality.quality_decile, quality.feed_share * 100, color=BLUE)
    ax[1].axhline(10, color=INK, lw=0.8, ls=":")
    ax[1].text(1.6, 10.6, "an equal split would be 10%", fontsize=8, color=INK)
    ax[1].set_xticks(quality.quality_decile)
    ax[1].set_xlabel("videos in ten groups, by long view rate when shown at random (1 = lowest)")
    ax[1].set_ylabel("share of the feed's shows, percent")
    ax[1].set_title("Where the feed sends its shows", fontsize=10)
    for a in ax:
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main(data_dir):
    con = build_tables(connect(data_dir))
    out, quality, length = summarise(con)
    RESULTS.mkdir(exist_ok=True)
    FIGURES.mkdir(exist_ok=True)
    (RESULTS / "random_exposure.json").write_text(json.dumps(out, indent=2))
    quality.to_csv(RESULTS / "feed_by_quality.csv", index=False)
    length.to_csv(RESULTS / "feed_by_length.csv", index=False)
    chart(out, quality, FIGURES / "random_exposure.png")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
