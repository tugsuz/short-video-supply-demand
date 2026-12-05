import datetime as dt

import numpy as np
import pandas as pd

from run_all import gini
from svsd import build

START = dt.date(2020, 7, 6)


def row(video, day, shows, author=1, upload=0, length=10, seconds_per_show=10, kind="NORMAL", likes=0):
    return {
        "video_id": video, "date": int((START + dt.timedelta(days=day)).strftime("%Y%m%d")),
        "author_id": author, "video_type": kind, "upload_dt": START + dt.timedelta(days=upload),
        "upload_type": "ShortImport", "video_duration": length * 1000.0, "show_cnt": shows, "play_cnt": shows,
        "play_duration": int(shows * seconds_per_show * 1000), "complete_play_cnt": shows // 2,
        "long_time_play_cnt": shows // 2, "short_time_play_cnt": 0, "like_cnt": likes, "follow_cnt": 0,
        "share_cnt": 0, "comment_cnt": 0,
    }


def make(rows, categories):
    cats = pd.DataFrame([{"video_id": v, "category": c} for v, c in categories.items()])
    return build.build_from_frames(pd.DataFrame(rows), cats)


def test_ads_are_left_out_and_age_is_counted_from_upload():
    con = make([row(1, 3, 100, upload=1), row(2, 3, 100, kind="AD")], {1: "Food", 2: "Food"})
    assert con.execute("SELECT COUNT(*) FROM videos").fetchone()[0] == 1
    assert con.execute("SELECT age_days FROM video_days").fetchone()[0] == 2


def test_category_shares_and_watch_index():
    # same length, so the watch index is seconds per show over the overall seconds per show
    rows = [row(1, 0, 300, seconds_per_show=12), row(2, 0, 100, seconds_per_show=4)]
    con = make(rows, {1: "Food", 2: "Pets"})
    got = con.execute("SELECT category, video_share, show_share, watch_index FROM category_supply_demand ORDER BY category").fetchall()
    assert got[0][0] == "Food" and got[0][1] == 0.5 and got[0][2] == 0.75
    overall = (300 * 12 + 100 * 4) / 400
    assert np.isclose(got[0][3], 12 / overall) and np.isclose(got[1][3], 4 / overall)


def test_watch_index_compares_within_length():
    # a long video and a short one, each exactly at the average of its own length group
    rows = [row(1, 0, 100, length=60, seconds_per_show=30), row(2, 0, 100, length=5, seconds_per_show=6)]
    con = make(rows, {1: "Food", 2: "Pets"})
    got = dict(con.execute("SELECT category, watch_index FROM category_supply_demand").fetchall())
    assert np.isclose(got["Food"], 1) and np.isclose(got["Pets"], 1)


def test_creator_ranking_and_running_share():
    rows = [row(1, 0, 700, author=1), row(2, 0, 200, author=2), row(3, 0, 100, author=2)]
    con = make(rows, {1: "Food", 2: "Food", 3: "Food"})
    got = con.execute("SELECT author_id, videos, cumulative_show_share FROM creator_exposure ORDER BY rank").fetchall()
    assert got == [(1, 1, 0.7), (2, 2, 1.0)]


def test_cold_start_fills_missing_days_with_zero():
    # uploaded on day 0, shown on days 0 and 2 only; followed for 14 days because the file runs to day 20
    rows = [row(1, 0, 60), row(1, 2, 40), row(2, 20, 10, upload=-30)]
    con = make(rows, {1: "Food", 2: "Food"})
    curve = dict(con.execute("SELECT age_days, share_of_all_shows FROM cold_start_curve").fetchall())
    assert len(curve) == 15 and np.isclose(sum(curve.values()), 1)
    assert np.isclose(curve[0], 0.6) and curve[1] == 0 and np.isclose(curve[2], 0.4)


def test_root_cause_finds_the_planted_fall():
    rows = []
    for day in range(30):
        shows = 400 if 14 <= day <= 18 else 1000
        rows.append(row(1, day, shows, upload=-40))
    con = make(rows, {1: "Food"})
    start, end = con.execute("SELECT drop_start, drop_end FROM root_cause_window").fetchone()
    assert start == START + dt.timedelta(days=14) and end == START + dt.timedelta(days=18)
    tree = dict(con.execute("SELECT period, shows_per_day FROM root_cause_tree").fetchall())
    assert tree["drop"] == 400 and tree["week before"] == 1000


def test_gini_is_zero_for_equal_shares_and_high_for_one_winner():
    assert np.isclose(gini([5, 5, 5, 5]), 0)
    assert gini([0, 0, 0, 100]) == 0.75


def test_random_exposure_tables():
    import duckdb
    from random_exposure import build_tables, top_share
    rows_random, rows_feed = [], []
    # video 1 is watched by everyone it is shown to at random, video 2 by no one
    for user in range(100):
        rows_random.append({"user_id": user, "video_id": 1, "is_click": 1, "long_view": 1, "is_like": 0, "tab": 1})
        rows_random.append({"user_id": user, "video_id": 2, "is_click": 0, "long_view": 0, "is_like": 0, "tab": 1})
    # the feed shows video 1 three times as often; one row on another tab must be ignored
    for user in range(60):
        rows_feed.append({"user_id": user, "video_id": 1, "is_click": 1, "long_view": 1, "is_like": 1, "tab": 1})
    for user in range(20):
        rows_feed.append({"user_id": user, "video_id": 2, "is_click": 1, "long_view": 1, "is_like": 0, "tab": 1})
    rows_feed.append({"user_id": 0, "video_id": 2, "is_click": 0, "long_view": 0, "is_like": 0, "tab": 4})
    con = duckdb.connect()
    con.register("raw_random", pd.DataFrame(rows_random))
    con.register("raw_feed", pd.DataFrame(rows_feed))
    con.register("raw_feed_before", pd.DataFrame({"video_id": [1, 1, 2]}))
    con.register("raw_videos", pd.DataFrame({"video_id": [1, 2], "video_duration": [10000.0, 90000.0]}))
    build_tables(con)
    rates = dict(con.execute("SELECT exposure, long_view_rate FROM exposure_rates").fetchall())
    assert rates == {"random": 0.5, "feed": 1.0}
    got = con.execute("SELECT video_id, random_long_view, feed_shows, feed_shows_before FROM pool_videos ORDER BY 1").fetchall()
    assert got == [(1, 1.0, 60, 2), (2, 0.0, 20, 1)]
    logged = con.execute("SELECT videos, feed_rate_as_logged, random_rate FROM logged_against_random").fetchone()
    assert logged == (1, 1.0, 1.0)          # only video 1 has 50 feed shows
    assert top_share([60, 20, 10, 10], 0.25) == 0.6
