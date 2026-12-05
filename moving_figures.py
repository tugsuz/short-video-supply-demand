"""Draw the two moving figures of the README from results/.

    python moving_figures.py

Writes figures/tiles.gif and figures/root_cause.gif. The same numbers give the same files.
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "docs"))
from build_page import load  # noqa: E402

FIGURES = ROOT / "figures"
PAPER, INK, SOFT, LINE = "#F1F2F8", "#1B1E3C", "#5C6183", "#D3D6E6"
BLUE, PINK, OLD = "#4B4FD9", "#C2185B", "#8187A8"
COLS, ROWS = 25, 4


def tile_colors(groups, key):
    out = []
    for g in groups:
        out += [g["color"]] * g[key]
    return out


def tiles(groups, path):
    before, after = tile_colors(groups, "video_tiles"), tile_colors(groups, "show_tiles")
    changing = [i for i in range(100) if before[i] != after[i]]
    hold, step = 24, 2            # frames to rest on each state, tiles that change per frame
    move = -(-len(changing) // step)
    frames = hold + move + hold + move

    fig = plt.figure(figsize=(8, 4.3), facecolor=PAPER)
    ax = fig.add_axes([0.04, 0.27, 0.92, 0.5])
    ax.set_xlim(0, COLS)
    ax.set_ylim(ROWS, 0)
    ax.axis("off")
    boxes = []
    for i in range(100):
        r, c = divmod(i, COLS)
        box = FancyBboxPatch((c + 0.1, r + 0.07), 0.8, 0.86, boxstyle="round,pad=0,rounding_size=0.12", linewidth=0, facecolor=before[i])
        ax.add_patch(box)
        boxes.append(box)
    title = fig.text(0.04, 0.87, "", fontsize=19, fontweight="bold", color=INK)
    fig.text(0.04, 0.80, "Kuaishou, 10,699 videos and 32 billion shows over 63 days. Each tile is one in a hundred.", fontsize=9.5, color=SOFT)
    legend = []
    for k, g in enumerate(groups):
        x = 0.04 + (k % 3) * 0.32
        y = 0.16 - (k // 3) * 0.08
        fig.patches.append(plt.Rectangle((x, y - 0.012), 0.012, 0.045, transform=fig.transFigure, facecolor=g["color"], linewidth=0))
        legend.append(fig.text(x + 0.022, y, "", fontsize=10.5, color=INK))

    def state(colors, name, key):
        for box, color in zip(boxes, colors):
            box.set_facecolor(color)
        title.set_text(name)
        for text, g in zip(legend, groups):
            text.set_text(f"{g['name']}  {g[key]}")

    def draw(f):
        if f < hold:
            state(before, "Of every 100 videos uploaded", "video_tiles")
        elif f < hold + move:
            done = set(changing[: (f - hold + 1) * step])
            state([after[i] if i in done else before[i] for i in range(100)], "Of every 100 shows on the feed", "show_tiles")
        elif f < hold + move + hold:
            state(after, "Of every 100 shows on the feed", "show_tiles")
        else:
            done = set(changing[: (f - 2 * hold - move + 1) * step])
            state([before[i] if i in done else after[i] for i in range(100)], "Of every 100 videos uploaded", "video_tiles")

    FuncAnimation(fig, draw, frames=frames).save(path, writer=PillowWriter(fps=10), dpi=100, savefig_kwargs={"facecolor": PAPER})
    plt.close(fig)


def root_cause(D, summary, path):
    days = pd.to_datetime(D["days"])
    ups = [D["uploads"].get(d, 0) for d in D["days"]]
    n = len(days)
    drop0, drop1 = pd.Timestamp(D["drop"][0]), pd.Timestamp(D["drop"][1])
    R = summary["root_cause"]
    fall = 1 - R["watch_hours_per_day_drop"] / R["watch_hours_per_day_before"]
    hold = 22

    fig, ax = plt.subplots(2, 1, figsize=(8, 4.6), sharex=True, height_ratios=[2.4, 1], facecolor=PAPER)
    fig.subplots_adjust(left=0.07, right=0.76, top=0.80, bottom=0.09, hspace=0.32)
    title = fig.text(0.07, 0.92, "Watch hours per day, by the age of the video", fontsize=14, fontweight="bold", color=INK)
    sub = fig.text(0.07, 0.86, "millions of hours; below, new videos entering per day", fontsize=9.5, color=SOFT)
    for a in ax:
        a.set_facecolor(PAPER)
        a.spines[["top", "right", "left"]].set_visible(False)
        a.spines["bottom"].set_color(LINE)
        a.tick_params(colors=SOFT, labelsize=8.5, length=0)
        a.grid(axis="y", color=LINE, linewidth=0.8)
        a.set_axisbelow(True)
        a.set_xlim(days[0] - pd.Timedelta(days=1), days[-1] + pd.Timedelta(days=1))
    ax[0].set_ylim(0, 3)
    ax[1].set_ylim(0, max(ups) * 1.1)
    young, = ax[0].plot([], [], color=BLUE, lw=2.2)
    old, = ax[0].plot([], [], color=OLD, lw=2.2)
    lab_y = ax[0].text(0, 0, "", color=BLUE, fontsize=9.5, fontweight="bold", va="center")
    lab_o = ax[0].text(0, 0, "", color=OLD, fontsize=9.5, fontweight="bold", va="center")
    bars = ax[1].bar(days, ups, width=0.75, color=OLD)
    shade = [a.axvspan(drop0 - pd.Timedelta(hours=12), drop1 + pd.Timedelta(hours=12), color=PINK, alpha=0.13, visible=False) for a in ax]
    ax[1].xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b %-d"))
    ax[1].xaxis.set_major_locator(matplotlib.dates.DayLocator(bymonthday=[1, 15]))

    def draw(f):
        k = min(f + 1, n)
        young.set_data(days[:k], D["young"][:k])
        old.set_data(days[:k], D["old"][:k])
        end = days[k - 1] + pd.Timedelta(days=1)
        lab_y.set_position((end, D["young"][k - 1]))
        lab_o.set_position((end, D["old"][k - 1]))
        lab_y.set_text("under 7 days old")
        lab_o.set_text("7 days old or more")
        for i, b in enumerate(bars):
            b.set_visible(i < k)
        seen = days[k - 1] >= drop0
        for s in shade:
            s.set_visible(seen)
        if k == n:
            title.set_text(f"Watch time fell {100 * fall:.0f}% in a week. Fewer new videos were the cause.")
            sub.set_text("Shaded: the five days of the fall. Older videos were watched as much as before.")

    FuncAnimation(fig, draw, frames=n + hold).save(path, writer=PillowWriter(fps=12), dpi=100, savefig_kwargs={"facecolor": PAPER})
    plt.close(fig)


if __name__ == "__main__":
    S, D, _, _ = load()
    FIGURES.mkdir(exist_ok=True)
    tiles(D["groups"], FIGURES / "tiles.gif")
    root_cause(D, S, FIGURES / "root_cause.gif")
    print("wrote figures/tiles.gif and figures/root_cause.gif")
