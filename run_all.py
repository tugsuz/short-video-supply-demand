"""Build every table from the KuaiRec files and write results/ and figures/.

    python run_all.py data
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from svsd import build

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
FIGURES = HERE / "figures"
MIN_VIDEOS = 100            # categories with fewer videos are left out of the category chart
BLUE, GREY, RED = "#4c72b0", "#8c8c8c", "#c44e52"


def gini(values):
    x = np.sort(np.asarray(values, dtype=float))
    n = len(x)
    return float((2 * np.arange(1, n + 1) - n - 1).dot(x) / (n * x.sum()))


def share_at(table, share_col, level):
    return float(table.loc[table[share_col] <= level, "cumulative_show_share"].max())


def spearman(a, b):
    return float(pd.Series(a).rank().corr(pd.Series(b).rank()))


def clean(ax):
    ax.spines[["top", "right"]].set_visible(False)


def place_labels(fig, ax, points):
    """Write each category next to its point, trying four positions so that labels do not overlap."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    taken = []
    for r in points.sort_values("video_share", ascending=False).itertuples():
        for dx, dy, ha, va in ((5, 4, "left", "bottom"), (5, -4, "left", "top"), (-5, 4, "right", "bottom"), (-5, -4, "right", "top")):
            text = ax.annotate(r.category, (r.shows_per_video_index, r.watch_index), xytext=(dx, dy),
                               textcoords="offset points", fontsize=8, ha=ha, va=va)
            box = text.get_window_extent(renderer)
            if not any(box.overlaps(other) for other in taken):
                taken.append(box)
                break
            text.remove()
        else:
            taken.append(box)
            ax.annotate(r.category, (r.shows_per_video_index, r.watch_index), xytext=(5, 4), textcoords="offset points", fontsize=8)


def chart_category(cat, path):
    big = cat[cat.videos >= MIN_VIDEOS]
    fig, ax = plt.subplots(figsize=(8.5, 5.5))
    ax.axhline(1, color=GREY, lw=0.8, ls=":")
    ax.axvline(1, color=GREY, lw=0.8, ls=":")
    ax.scatter(big.shows_per_video_index, big.watch_index, s=30 + 600 * big.video_share, color=BLUE, alpha=0.75, edgecolor="white")
    ax.set_xscale("log")
    ax.set_xticks([0.3, 0.5, 1, 2, 4])
    ax.set_xticklabels(["0.3", "0.5", "1", "2", "4"])
    ax.minorticks_off()
    place_labels(fig, ax, big)
    ax.set_xlabel("shows per video, against the average video (log scale)")
    ax.set_ylabel("watch time per show, against videos of the same length")
    ax.set_title("Left of 1: less distribution per video. Above 1: watched longer than its length predicts.", fontsize=10)
    clean(ax)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def chart_lorenz(creators, videos, path):
    fig, ax = plt.subplots(figsize=(6, 4.6))
    ax.plot(creators.creator_share * 100, creators.cumulative_show_share * 100, color=BLUE, lw=2, label="creators")
    ax.plot(videos.video_share * 100, videos.cumulative_show_share * 100, color=GREY, lw=2, label="videos")
    ax.plot([0, 100], [0, 100], color="black", lw=0.6, ls=":")
    ax.set_xlim(0, 40)
    ax.set_ylim(0, 100)
    ax.set_xlabel("largest creators or videos, percent of all")
    ax.set_ylabel("share of all shows, percent")
    ax.legend(frameon=False, fontsize=9, loc="lower right")
    clean(ax)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def chart_cold_start(curve, follow, path):
    fig, ax = plt.subplots(1, 2, figsize=(10, 4))
    ax[0].bar(curve.age_days, curve.share_of_all_shows * 100, color=BLUE)
    ax[0].set_xlabel("days since upload")
    ax[0].set_ylabel("share of the first 14 days of shows, percent")
    ax[0].set_title("When a new video gets its shows", fontsize=10)
    x = np.arange(len(follow))
    ax[1].bar(x - 0.2, follow.later_shows_high_likes / follow.later_shows_low_likes, width=0.4, color=BLUE, label="early likes per show")
    ax[1].bar(x + 0.2, follow.later_shows_high_watch / follow.later_shows_low_watch, width=0.4, color=GREY, label="early watch time")
    ax[1].axhline(1, color="black", lw=0.8, ls=":")
    ax[1].set_xticks(x)
    ax[1].set_xticklabels([f"{v:,.0f}" for v in follow.median_early_shows], fontsize=8)
    ax[1].set_xlabel("shows in the first two days (median of the group)")
    ax[1].set_ylabel("later shows, top third over bottom third")
    ax[1].set_title("Does later distribution follow early response?", fontsize=10)
    ax[1].legend(frameon=False, fontsize=8)
    for a in ax:
        clean(a)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def chart_root_cause(con, window, path):
    by_age = con.execute("""
        SELECT day,
               CASE WHEN age_days <= 6 THEN 'videos under 7 days old' ELSE 'videos 7 days old or more' END AS age_group,
               SUM(watch_seconds) / 3600.0 / 1e6 AS watch_hours_m
        FROM video_days GROUP BY 1, 2 ORDER BY 1""").df()
    uploads = con.execute("SELECT * FROM uploads_per_day").df()
    fig, ax = plt.subplots(2, 1, figsize=(9, 5.6), sharex=True, height_ratios=[2, 1])
    for name, color in (("videos under 7 days old", BLUE), ("videos 7 days old or more", GREY)):
        d = by_age[by_age.age_group == name]
        ax[0].plot(pd.to_datetime(d.day), d.watch_hours_m, color=color, lw=1.8)
        ax[0].annotate(name, (pd.to_datetime(d.day).iloc[-1], d.watch_hours_m.iloc[-1]), xytext=(4, 0),
                       textcoords="offset points", fontsize=8, color=color, va="center")
    ax[0].set_ylabel("watch hours per day, millions")
    ax[0].set_ylim(0, None)
    ax[1].bar(pd.to_datetime(uploads.day), uploads.uploads, color=GREY, width=0.8)
    ax[1].set_ylabel("new videos per day")
    for a in ax:
        a.axvspan(pd.Timestamp(window.drop_start), pd.Timestamp(window.drop_end) + pd.Timedelta(days=1), color=RED, alpha=0.10)
        clean(a)
    ax[0].set_title("Shaded: the five days of the fall", fontsize=10)
    ax[0].set_xlim(right=pd.to_datetime(by_age.day).max() + pd.Timedelta(days=13))
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main(data_dir):
    RESULTS.mkdir(exist_ok=True)
    FIGURES.mkdir(exist_ok=True)
    con = build.build(data_dir)
    df = lambda sql: con.execute(sql).df()

    tree = df("SELECT * FROM daily_tree")
    cat = df("SELECT * FROM category_supply_demand")
    creators = df("SELECT * FROM creator_exposure ORDER BY rank")
    videos = df("SELECT * FROM video_exposure ORDER BY video_share")
    conc = df("SELECT * FROM daily_concentration")
    curve = df("SELECT * FROM cold_start_curve")
    follow = df("SELECT * FROM cold_start_follow")
    window = df("SELECT * FROM root_cause_window").iloc[0]
    rc_tree = df("SELECT * FROM root_cause_tree").set_index("period")
    rc_age = df("SELECT * FROM root_cause_by_age")
    change = df("SELECT * FROM watch_hours_change")

    tree.to_csv(RESULTS / "daily_tree.csv", index=False)
    cat.to_csv(RESULTS / "category_supply_demand.csv", index=False)
    conc.to_csv(RESULTS / "daily_concentration.csv", index=False)
    curve.to_csv(RESULTS / "cold_start_curve.csv", index=False)
    follow.to_csv(RESULTS / "cold_start_follow.csv", index=False)
    rc_age.to_csv(RESULTS / "root_cause_by_age.csv", index=False)
    df("SELECT * FROM uploads_per_day").to_csv(RESULTS / "uploads_per_day.csv", index=False)
    df("""
        SELECT day,
               SUM(watch_seconds) FILTER (WHERE age_days <= 6) / 3600.0 AS under_7_days,
               SUM(watch_seconds) FILTER (WHERE age_days > 6) / 3600.0  AS "7_days_or_more"
        FROM video_days GROUP BY 1 ORDER BY 1""").to_csv(RESULTS / "watch_hours_by_age.csv", index=False)
    step = max(1, len(creators) // 400)
    creators.iloc[::step][["creator_share", "cumulative_show_share"]].to_csv(RESULTS / "creator_lorenz.csv", index=False)

    big = cat[cat.videos >= MIN_VIDEOS]
    age = rc_age.pivot(index="age_group", columns="period", values="watch_hours_per_day")
    young = age.index[:2]
    worst = change.loc[change.day == window.drop_start].iloc[0]
    n_videos, n_creators, first_day, last_day, shows = con.execute(
        "SELECT (SELECT COUNT(*) FROM videos), (SELECT COUNT(DISTINCT author_id) FROM videos), MIN(day), MAX(day), SUM(shows) FROM video_days"
    ).fetchone()
    summary = {
        "videos": int(n_videos), "creators": int(n_creators), "days": int(len(tree)),
        "first_day": str(first_day), "last_day": str(last_day), "shows": int(shows),
        "watch_hours": float(tree.watch_hours.sum()),
        "plays_per_show": float((tree.plays_per_show * tree.shows).sum() / tree.shows.sum()),
        "seconds_per_play": float(tree.watch_hours.sum() * 3600 / (tree.plays_per_show * tree.shows).sum()),
        "categories_in_chart": int(len(big)),
        "category_rank_correlation": {
            "shows_per_video_with_watch_index": spearman(big.shows_per_video_index, big.watch_index),
            "shows_per_video_with_likes": spearman(big.shows_per_video_index, big.likes_per_1000_shows),
            "shows_per_video_with_follows": spearman(big.shows_per_video_index, big.follows_per_1000_shows),
        },
        "creators_top_1_percent_share": share_at(creators, "creator_share", 0.01),
        "creators_top_10_percent_share": share_at(creators, "creator_share", 0.10),
        "creators_bottom_half_share": 1 - share_at(creators, "creator_share", 0.50),
        "creator_gini": gini(creators.shows),
        "videos_top_1_percent_share": share_at(videos, "video_share", 0.01),
        "videos_top_10_percent_share": share_at(videos, "video_share", 0.10),
        "median_shows_per_video": float(videos.shows.median()),
        "creators_with_one_video": float((creators.videos == 1).mean()),
        "daily_top_1_percent_share_median": float(conc.top_1_percent_share.median()),
        "cold_start_videos": int(curve.videos.iloc[0]),
        "cold_start_share_first_two_days": float(curve.share_of_all_shows.iloc[:2].sum()),
        "cold_start_share_first_week": float(curve.share_of_all_shows.iloc[:7].sum()),
        "follow_likes_ratio_by_group": [float(v) for v in follow.later_shows_high_likes / follow.later_shows_low_likes],
        "follow_watch_ratio_by_group": [float(v) for v in follow.later_shows_high_watch / follow.later_shows_low_watch],
        "root_cause": {
            "drop_start": str(window.drop_start), "drop_end": str(window.drop_end),
            "worst_day_change": float(worst.change),
            "watch_hours_per_day_before": float(rc_tree.loc["week before", "watch_hours_per_day"]),
            "watch_hours_per_day_drop": float(rc_tree.loc["drop", "watch_hours_per_day"]),
            "shows_change": float(rc_tree.loc["drop", "shows_per_day"] / rc_tree.loc["week before", "shows_per_day"] - 1),
            "seconds_per_play_change": float(rc_tree.loc["drop", "seconds_per_play"] / rc_tree.loc["week before", "seconds_per_play"] - 1),
            "loss_from_videos_under_7_days": float((age.loc[young, "week before"] - age.loc[young, "drop"]).sum()),
            "loss_from_older_videos": float((age.drop(young)["week before"] - age.drop(young)["drop"]).sum()),
            "new_video_days_before": float(rc_age[(rc_age.period == "week before") & rc_age.age_group.str.startswith("1.")].videos_per_day.iloc[0]),
            "new_video_days_drop": float(rc_age[(rc_age.period == "drop") & rc_age.age_group.str.startswith("1.")].videos_per_day.iloc[0]),
        },
    }
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=2))

    chart_category(cat, FIGURES / "category.png")
    chart_lorenz(creators, videos, FIGURES / "concentration.png")
    chart_cold_start(curve, follow, FIGURES / "cold_start.png")
    chart_root_cause(con, window, FIGURES / "root_cause.png")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
