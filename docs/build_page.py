"""Build the project page (docs/index.html) from results/.

    python docs/build_page.py
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
REPO = "https://github.com/tugsuz/short-video-supply-demand"

# The groups shown in the opening chart. Everything else is "All other categories".
GROUPS = [
    ("Local news", ["Local news"], "#4B4FD9"),
    ("Short drama", ["Short drama"], "#D99A0B"),
    ("Fashion and looks", ["Fashion", "Looks"], "#C2185B"),
    ("Relationships", ["Relationships"], "#00A0A8"),
    ("Comedy", ["Comedy"], "#F0623E"),
]
OTHER = ("All other categories", "#B4B9CE")
MIN_VIDEOS = 300      # categories in the table of section 1


def to_hundred(shares):
    """Round shares to whole numbers that add up to 100 (largest remainders get the spare units)."""
    raw = [100 * s for s in shares]
    base = [int(x) for x in raw]
    spare = 100 - sum(base)
    order = sorted(range(len(raw)), key=lambda i: raw[i] - base[i], reverse=True)
    for i in order[:spare]:
        base[i] += 1
    return base


def load():
    S = json.loads((RES / "summary.json").read_text())
    cat = pd.read_csv(RES / "category_supply_demand.csv")
    groups, used = [], []
    for name, members, color in GROUPS:
        d = cat[cat.category.isin(members)]
        used += members
        groups.append({"name": name, "color": color, "videos": float(d.video_share.sum()), "shows": float(d.show_share.sum())})
    rest = cat[~cat.category.isin(used)]
    groups.append({"name": OTHER[0], "color": OTHER[1], "videos": float(rest.video_share.sum()), "shows": float(rest.show_share.sum())})
    for g, v, s in zip(groups, to_hundred([g["videos"] for g in groups]), to_hundred([g["shows"] for g in groups])):
        g["video_tiles"], g["show_tiles"] = v, s

    table = cat[cat.videos >= MIN_VIDEOS].copy()
    table["ratio"] = table.show_share / table.video_share
    table = table.sort_values("ratio", ascending=False)
    rows = [{"name": r.category, "videos": r.video_share, "shows": r.show_share, "watch": r.watch_index,
             "likes": r.likes_per_1000_shows, "follows": r.follows_per_1000_shows} for r in table.itertuples()]

    curve = pd.read_csv(RES / "cold_start_curve.csv")
    follow = pd.read_csv(RES / "cold_start_follow.csv")
    tree = pd.read_csv(RES / "daily_tree.csv")
    uploads = pd.read_csv(RES / "uploads_per_day.csv")
    age = pd.read_csv(RES / "root_cause_by_age.csv")
    young_old = pd.read_csv(RES / "watch_hours_by_age.csv")
    X = json.loads((RES / "random_exposure.json").read_text())
    quality = pd.read_csv(RES / "feed_by_quality.csv")
    data = {
        "groups": groups,
        "rows": rows,
        "cold": [float(x) for x in curve.share_of_all_shows],
        "follow": [{"early": float(r.median_early_shows), "likes": float(r.later_shows_high_likes / r.later_shows_low_likes),
                    "watch": float(r.later_shows_high_watch / r.later_shows_low_watch)} for r in follow.itertuples()],
        "days": list(young_old.day),
        "young": [round(float(x) / 1e6, 3) for x in young_old.under_7_days],
        "old": [round(float(x) / 1e6, 3) for x in young_old["7_days_or_more"]],
        "uploads": {d: int(u) for d, u in zip(uploads.day, uploads.uploads)},
        "drop": [S["root_cause"]["drop_start"][:10], S["root_cause"]["drop_end"][:10]],
        "random": {
            "pairs": [{"name": "long view", "random": X["rates"]["long_view_rate"]["random"], "feed": X["rates"]["long_view_rate"]["feed"]},
                      {"name": "click", "random": X["rates"]["click_rate"]["random"], "feed": X["rates"]["click_rate"]["feed"]}],
            "deciles": [float(v) for v in quality.feed_share],
        },
        "shares": {
            "top1": S["creators_top_1_percent_share"],
            "next9": S["creators_top_10_percent_share"] - S["creators_top_1_percent_share"],
            "next40": 1 - S["creators_bottom_half_share"] - S["creators_top_10_percent_share"],
            "bottom50": S["creators_bottom_half_share"],
        },
    }
    return S, data, age, X


def pct(x, d=0):
    return f"{100 * x:.{d}f}%"


def page(S, D, age, X):
    R = S["root_cause"]
    cr = S["category_rank_correlation"]
    a = age.pivot(index="age_group", columns="period", values="watch_hours_per_day") / 1e6
    n = age.pivot(index="age_group", columns="period", values="videos_per_day")
    age_rows = "".join(
        f"<tr><th>{g[3:]}</th><td>{n.loc[g, 'week before']:,.0f}</td><td>{n.loc[g, 'drop']:,.0f}</td>"
        f"<td>{a.loc[g, 'week before']:.2f}</td><td>{a.loc[g, 'drop']:.2f}</td></tr>" for g in a.index)
    lk = S["follow_likes_ratio_by_group"]
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>What a short-video feed shows, and what creators upload</title>
<meta name="description" content="Supply, demand and distribution on a short-video feed, from Kuaishou's public KuaiRec data.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,400..800&family=Schibsted+Grotesk:wght@400;500;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="style.css">
</head>
<body>
<header class="top">
  <a class="who" href="https://github.com/tugsuz">Mehmet Tugsuz</a>
  <nav><a href="{REPO}">Code and SQL</a><a href="{REPO}#readme">Full write-up</a></nav>
</header>

<main>
<section class="hero">
  <h1>What creators upload is not what the feed shows.</h1>
  <p class="lede">Kuaishou is a short-video app with hundreds of millions of users. Its public KuaiRec data has the app's own daily counts for {S["videos"]:,} videos from {S["creators"]:,} creators over {S["days"]} days in 2020: {S["shows"] / 1e9:.1f} billion shows and {S["watch_hours"] / 1e6:.0f} million hours watched. I used it to ask what a content team asks about its feed.</p>
  <div class="switch" role="group" aria-label="What the hundred tiles stand for">
    <button id="bVideos" aria-pressed="true">100 videos uploaded</button>
    <button id="bShows" aria-pressed="false">100 shows on the feed</button>
  </div>
  <div id="tiles" class="tiles" aria-hidden="true"></div>
  <ul id="legend" class="legend"></ul>
  <p class="note">Each tile is one in a hundred. Press the two buttons to compare. Local news is {pct(D["groups"][0]["videos"])} of the videos and {pct(D["groups"][0]["shows"])} of the shows. Fashion and looks are {pct(D["groups"][2]["videos"])} of the videos and {pct(D["groups"][2]["shows"])} of the shows.</p>
</section>

<section>
  <h2>The feed follows watch time. It does not follow likes or follows.</h2>
  <p>For each category, the hollow dot is its share of videos and the filled dot is its share of shows. The watch time column compares a show with shows of videos of the same length, because a 60 second video collects more seconds than a 6 second one. A value of 1.10 means 10% more watch time than the length predicts.</p>
  <p>Across {S["categories_in_chart"]} categories, shows per video rise with watch time (rank correlation {cr["shows_per_video_with_watch_index"]:.2f}). They do not rise with likes ({cr["shows_per_video_with_likes"]:.2f}) or with follows ({cr["shows_per_video_with_follows"]:.2f}). If follows matter for creator growth, watch time will not carry them.</p>
  <div class="scroll"><table class="dumb" id="dumb">
    <thead><tr><th>Category</th><th class="plot"><span class="key"><i class="o"></i>share of videos</span><span class="key"><i class="f"></i>share of shows</span></th><th>Watch time</th><th>Likes per 1,000 shows</th><th>Follows per 1,000 shows</th></tr></thead>
    <tbody></tbody>
  </table></div>
  <p class="note">Categories with at least {MIN_VIDEOS} videos. Relationships holds attention ({D["rows"][-1]["watch"]:.2f}) and gets the least distribution for its supply. That is a reason to test more distribution there. It is not a measured effect.</p>
</section>

<section>
  <h2>One creator in a hundred gets {100 * S["creators_top_1_percent_share"]:.0f} of every 100 shows.</h2>
  <p>Creators are ranked by the shows their videos got. The bar is all shows, split by which creators got them.</p>
  <div id="conc" class="conc"></div>
  <p class="note">The half of creators with the fewest shows get {pct(S["creators_bottom_half_share"], 1)} of them, too thin to draw. An average over creators is a number about a few hundred of them. A growth metric for creators should be a median, or a share that reaches a threshold.</p>
</section>

<section>
  <h2>A new video gets {100 * S["cold_start_share_first_two_days"]:.0f}% of its first two weeks of shows by the end of day two.</h2>
  <p>{S["cold_start_videos"]:,} videos were uploaded early enough to follow for 14 days. Drag the day to see how much of their shows has arrived.</p>
  <div class="scrub">
    <div class="track"><div id="fill" class="fill"></div><div id="ticks" class="ticks"></div></div>
    <input id="day" type="range" min="0" max="14" value="1" aria-label="Days since upload">
    <p id="scrubText" class="readout"></p>
  </div>
  <p>Does the feed then give more to the videos people respond to? Among videos with a similar start, the third with the most early likes per show gets {min(lk):.1f} to {max(lk):.1f} times the later shows of the third with the fewest. Early watch time does not work the same way: for small videos, the ones watched longest early get far fewer shows later. The data cannot say why. A test on new-video distribution has to be read by day two, because that is when most of it has happened.</p>
</section>

<section>
  <h2>Watch time fell {100 * (1 - R["watch_hours_per_day_drop"] / R["watch_hours_per_day_before"]):.0f}% in a week. Fewer new videos were the cause.</h2>
  <p>The largest fall in daily watch hours starts on 12 August 2020. I split it in four steps.</p>
  <ol class="steps">
    <li><b>How big?</b> {R["watch_hours_per_day_before"] / 1e6:.2f} million hours per day in the week before, {R["watch_hours_per_day_drop"] / 1e6:.2f} million in the five days of the fall.</li>
    <li><b>Which part of the metric?</b> Watch hours are shows times seconds per play. Shows fell {pct(-R["shows_change"])}, seconds per play {pct(-R["seconds_per_play_change"])}.</li>
    <li><b>Old videos or new ones?</b> Videos under a week old lost {R["loss_from_videos_under_7_days"] / 1e6:.2f} million hours per day. Older videos lost nothing.</li>
    <li><b>Fewer new videos, or less for each?</b> Fewer. Videos in their first two days went from {R["new_video_days_before"]:,.0f} to {R["new_video_days_drop"]:,.0f} per day, and each one got more watch time, not less.</li>
  </ol>
  <div id="rc" class="rc"></div>
  <div class="scroll"><table class="plain">
    <thead><tr><th>Age of the video</th><th>Videos per day, week before</th><th>Videos per day, fall</th><th>Watch hours per day (millions), week before</th><th>Fall</th></tr></thead>
    <tbody>{age_rows}</tbody>
  </table></div>
  <p class="note">A limit that matters: the file is a sample of videos, and the number of new videos per day in it also reflects how the sample was drawn. So this explains the fall in this file. On the app's own tables the same four steps would end with the next question, why uploads fell.</p>
</section>

<section>
  <h2>Shown at random, a video gets a long view {100 * X["rates"]["long_view_rate"]["random"]:.0f}% of the time. Chosen by the feed, {100 * X["rates"]["long_view_rate"]["feed"]:.0f}%.</h2>
  <p>Everything above describes what the feed did. It cannot say whether the feed was right, because a video's numbers depend on who it was shown to. A second public file from the same app fixes that. For 17 days in 2022 the app filled some feed slots with a video drawn at random from a pool of {X["pool_videos"]:,} videos: {X["random_shows"]:,} random shows, next to the {X["feed_shows"]:,} shows the feed chose from the same pool for the same users.</p>
  <div id="pairs" class="pairs"></div>
  <p>Does the feed send its shows to the videos a random viewer watches? Yes. The videos are in ten groups by their long view rate when shown at random. The top group gets {pct(X["feed_share_top_quality_decile"])} of the feed's shows and the bottom group {pct(X["feed_share_bottom_quality_decile"])}.</p>
  <div id="deciles" class="deciles"></div>
  <p>Two cautions come with it. The feed follows its own past more than it follows what viewers watch: the rank correlation of a video's shows with its shows two weeks earlier is {X["rank_correlation_feed_shows_with_feed_shows_before"]:.2f}, against {X["rank_correlation_feed_shows_with_random_long_view"]:.2f} with its random long view rate, and {pct(X["videos_never_shown_by_feed"])} of the pool was never shown at all. And the feed's own log cannot rate a video. For videos with at least 50 feed shows the log says {pct(X["feed_rate_as_logged"])} long views, and random exposure says {pct(X["random_rate_same_videos"])}, in a different order of videos. To compare videos, creators or categories, a team needs a small slice of random exposure, or an experiment.</p>
</section>

<section class="end">
  <h2>How it is built, and what it cannot say</h2>
  <ul>
    <li>Seven SQL files with window functions, run in DuckDB, build every table. Eight tests check them on small hand-made tables.</li>
    <li>The videos are a sample chosen because a panel of users watched them. Shares of supply describe the sample. The daily counts for each video cover all users.</li>
    <li>Only the last section rests on random exposure. Before it, a gap between distribution and watch time is a reason to test, not an effect size.</li>
    <li>One app, two months in 2020 and 17 days in 2022. The category names are the app's own, translated by me.</li>
  </ul>
  <p><a class="btn" href="{REPO}">Read the SQL on GitHub</a></p>
  <p class="note">Data: KuaiRec and KuaiRand-Pure (Gao et al., CIKM 2022), CC BY-SA 4.0.</p>
</section>
</main>

<script>const D = {json.dumps(D, separators=(",", ":"))};</script>
<script src="page.js"></script>
</body>
</html>
"""


if __name__ == "__main__":
    S, D, age, X = load()
    (ROOT / "docs" / "index.html").write_text(page(S, D, age, X))
    print("wrote docs/index.html")
