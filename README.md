# Supply, demand and distribution on a short-video feed

A short-video app decides every day which videos to show. This project uses public data from Kuaishou, a large Chinese short-video app, to ask the questions a content team asks about that decision:

1. Which kinds of content get more distribution than their supply, and which get less?
2. Does distribution go where viewers watch longest?
3. How concentrated is exposure across creators?
4. What happens to a new video in its first days, and does later distribution follow early response?
5. Watch time fell by a quarter in one week. Why?
6. Does the feed send its shows to the videos a random viewer would watch, and can the feed's own log be trusted to rate a video?

**Project page: <https://tugsuz.github.io/short-video-supply-demand/>**

![Of every 100 videos uploaded and of every 100 shows on the feed, by category](figures/tiles.gif)

The data is KuaiRec (Gao et al., 2022): 10,699 videos from 8,340 creators, with the app's own daily counts for each video over 63 days (2020-07-05 to 2020-09-05). The counts cover all users of the app, 32.3 billion shows and 172 million hours watched.

Question 6 uses a second public file from the same app, KuaiRand-Pure (Gao et al., 2022), in which some feed slots were filled with a video drawn at random.

Everything is built with SQL in DuckDB (`sql/`). The numbers below come from `results/`, written by `python run_all.py data`.

## What I would tell the team

| Finding | Number | What to do with it |
|---|---|---|
| Distribution follows watch time, not likes or follows. | Across 26 categories, shows per video rise with watch time (rank correlation 0.43) and not with likes (0.03) or follows (-0.09). | If follows matter for creator growth, they need their own place in the ranking goal or in the scorecard. Watch time will not carry them. |
| Some categories hold attention and get little distribution. | Relationships: 5.0% of videos, 1.5% of shows, watch time 13% above videos of the same length. | Candidates for a distribution test. The data shows a gap, not what would happen if it were closed. |
| Two categories are a large part of supply and hold attention least. | Fashion and Looks are 17% of videos and 7% of shows, with watch time about 32% below videos of the same length. | More supply here does not add watch time. Looks does bring follows (6.4 per 1,000 shows), so judge it on that. |
| Exposure is very concentrated. | The top 1% of creators get 28% of shows and the top 10% get 85%. The bottom half get 0.1%. | Any creator growth metric that is an average is a metric about a few hundred creators. Track the median and the share that reach a threshold. |
| A new video is decided early. | 43% of a video's first two weeks of shows arrive on the day of upload and the day after. | Tests on new-video distribution need results by day two. Weekly reads are too late. |
| The feed finds the videos people watch, and its own log overstates them. | Shown at random, a video gets a long view on 9% of shows. Chosen by the feed, the same videos get 35%. The tenth of videos that random viewers watch most gets 33% of the feed's shows. | Do not rate content by rates read from the feed's log. Keep a small share of random exposure to measure it. |
| The fall in watch time was a supply gap. | Watch hours fell 27%. All of it came from videos under a week old, because far fewer new videos entered. | Before reading a fall in watch time as a demand problem, split it by the age of the content. |

## 1. Supply against distribution, by category

For each category the table has its share of videos (supply), its share of shows (distribution), and what viewers did with a show (demand).

Watch time depends on how long a video is. A 60 second video collects more seconds than a 6 second one, and short videos loop. So watch time is compared with what videos of the same length get on average. An index of 1.10 means 10% more watch time per show than its length predicts.

| Category | Share of videos | Share of shows | Shows per video (average = 1) | Watch time index | Likes per 1,000 shows | Follows per 1,000 shows |
|---|---:|---:|---:|---:|---:|---:|
| Local news | 10.2% | 24.6% | 2.40 | 1.14 | 29 | 1.2 |
| Short drama | 1.4% | 6.0% | 4.24 | 1.10 | 31 | 6.1 |
| Comedy | 3.4% | 7.5% | 2.20 | 1.04 | 24 | 3.4 |
| Relationships | 5.0% | 1.5% | 0.30 | 1.13 | 36 | 4.2 |
| Selfies | 3.5% | 2.2% | 0.62 | 1.06 | 36 | 3.8 |
| Daily life | 3.9% | 3.1% | 0.79 | 1.03 | 26 | 2.7 |
| Fashion | 9.7% | 3.7% | 0.38 | 0.70 | 18 | 2.7 |
| Looks | 7.7% | 3.3% | 0.43 | 0.66 | 47 | 6.4 |

The full table is `results/category_supply_demand.csv`.

![Categories by shows per video and watch time index](figures/category.png)

## 2. Exposure across creators

87% of the creators in the file have one video in it, so this is close to a ranking of videos by creator. The Gini coefficient of shows across creators is 0.90. Day by day, the top 1% of the videos shown that day take a median of 40% of the day's shows.

![Share of all shows held by the largest creators and videos](figures/concentration.png)

## 3. The first days of a new video

7,172 videos were uploaded inside the window early enough to follow for 14 days. 43% of their shows in those 14 days arrive in the first two days and 77% in the first week.

Does the feed give more to videos that viewers respond to early? Videos are put in five groups by how many shows they got in the first two days. Inside each group, the top third by early response is compared with the bottom third on the shows they get on days 2 to 14.

| Shows in the first two days (median of the group) | Later shows, top third over bottom third by early likes per show | The same by early watch time |
|---:|---:|---:|
| 2,798 | 1.6 | 0.11 |
| 13,328 | 2.6 | 0.06 |
| 57,758 | 3.3 | 0.45 |
| 377,540 | 2.1 | 0.97 |
| 4,201,925 | 1.3 | 1.25 |

Early likes go with more distribution later in every group, by a factor of 1.3 to 3.3. Early watch time does not: among small videos, those watched longest early get far fewer shows later. I do not know the reason from this data. One reading is that a small video is first shown to the creator's own followers, who watch it through, and that this says little about how strangers will respond. The file has no field for where a show happened, so this stays a guess.

This is a comparison, not an experiment. Videos with more early likes may differ in other ways.

![Share of the first 14 days of shows by day since upload, and later shows by early response](figures/cold_start.png)

## 4. Metric anomaly: root cause

`sql/root_cause.sql` compares each day's watch hours with the same weekday one week before. The largest fall is on 2020-08-12, 37% below the week before. The five days from then on are compared with the same five days of the week before.

| Step | Question | What the data says |
|---|---|---|
| 1 | How big is it? | 3.71 million watch hours per day before, 2.70 million in the fall, 27% less. |
| 2 | Which part of the metric tree? | Watch hours = shows x plays per show x seconds per play. Shows fell 20%. Seconds per play fell 8%. Plays per show did not move. |
| 3 | Old content or new content? | New. Videos under a week old lost 1.02 million hours per day. Older videos lost nothing. |
| 4 | Fewer new videos, or less for each one? | Fewer. Videos in their first two days went from 511 to 116 per day. The ones that did enter got more watch time each, not less. |

| Age of the video | Videos per day, week before | Videos per day, fall | Watch hours per day (millions), week before | Fall |
|---|---:|---:|---:|---:|
| new (day 0 or 1) | 511 | 116 | 1.43 | 0.78 |
| 2 to 6 days | 1,266 | 767 | 1.01 | 0.64 |
| 7 to 29 days | 2,776 | 3,446 | 1.18 | 1.18 |
| 30 days or more | 1,777 | 2,628 | 0.08 | 0.10 |

**Finding.** The fall is a supply gap. Fewer new videos entered, and a video collects most of its watch time in its first week (section 3). Older videos were watched as much as before.

**A limit that matters here.** The file holds a sample of videos, and the number of new videos per day in it reflects how the sample was drawn as well as what creators uploaded. So this explains the fall in this file. On the app's own tables the same four steps would run on all videos, and step 4 would lead to the next question: why did uploads fall?

![Watch hours per day for videos under and over seven days old, drawn day by day, with new videos per day below](figures/root_cause.gif)

## 5. Random exposure against the feed

Sections 1 to 4 describe what the feed did. They cannot say whether it was right, because a video's numbers depend on who the feed chose to show it to. KuaiRand-Pure removes that problem for a pool of 7,537 videos. For 17 days in 2022 the app filled some feed slots with a video drawn at random from the pool: 1,178,025 random shows, about 161 per video. The same file has the 223,513 shows that the feed itself chose from the same pool, for the same users, on the same screen.

**What targeting is worth.** Shown at random, a video is clicked on 18% of shows and gets a long view on 8.5%. Chosen by the feed, the same pool is clicked on 50% of shows and gets a long view on 35.2%.

**Does the feed send its shows to the videos a random viewer watches?** Yes. Videos are put in ten groups by their long view rate under random exposure. The top group gets 33% of the feed's shows and the bottom group 2%. The rank correlation between a video's feed shows and its random long view rate is 0.38.

**But it follows its own past more.** The rank correlation between a video's feed shows in these 17 days and its feed shows in the two weeks before is 0.70. 23% of the pool was never shown by the feed in the 17 days. The top 1% of videos got 20% of the feed's shows and the top 10% got 67%.

**Can the feed's log rate a video?** No. For the 1,117 videos with at least 50 feed shows, the long view rate in the feed's log is 36%. Under random exposure the same videos have 14%. Counting each video once and not once per show barely changes the logged rate (35%), so the gap does not come from which videos are shown. It comes from who they are shown to. The order of videos differs too: the rank correlation between the logged rate and the random rate is 0.37. The random rate itself is steady enough to judge this (two random halves of each video's shows agree with a rank correlation of 0.71).

| Video length | Videos in the pool | Share of the pool | Share of feed shows | Long view rate when shown at random |
|---|---:|---:|---:|---:|
| up to 15 s | 774 | 10.3% | 13.4% | 11.2% |
| 15 to 30 s | 959 | 12.7% | 14.8% | 8.0% |
| 30 to 60 s | 1,068 | 14.2% | 15.3% | 9.2% |
| 60 to 120 s | 2,095 | 27.8% | 21.7% | 9.4% |
| over 120 s | 2,403 | 31.9% | 33.3% | 7.7% |
| length not known | 238 | 3.2% | 1.6% | 2.1% |

Videos of 60 to 120 seconds are 28% of the pool and get 22% of the feed's shows, with a random long view rate above the average. Among videos of known length, that is the one group the feed serves less than its share.

![Click and long view rates when shown at random and when chosen by the feed, and the feed's shows by ten groups of videos](figures/random_exposure.png)

**What a team should do with this.** A rate from the feed's log describes the video and the audience the feed picked for it, together. To compare videos, creators or categories, use random exposure, or an experiment. A small random slice is cheap next to the cost of ranking content by a number that is more than twice too high and in a different order.

## How it is built

| File | What it does |
|---|---|
| `sql/videos.sql` | One row per video, ads left out, with length groups |
| `sql/daily.sql` | One row per video and day; the daily metric tree |
| `sql/category.sql` | Supply, distribution and demand by category, with watch time compared inside length groups |
| `sql/creators.sql` | Creators and videos ranked by shows, with running shares (window functions) |
| `sql/cold_start.sql` | The first 14 days of new videos, and later shows by early response |
| `sql/root_cause.sql` | The largest fall in watch hours, split by the metric tree and by video age |
| `sql/random_exposure.sql`, `random_exposure.py` | Random exposure against the feed on KuaiRand-Pure |
| `svsd/build.py` | Loads the files into DuckDB and runs the SQL in order |
| `run_all.py` | Writes `results/` and `figures/` |
| `moving_figures.py` | Draws the two moving figures from `results/` |
| `docs/` | The project page; `docs/build_page.py` rebuilds it from `results/` |
| `categories_en.csv` | English names for the app's Chinese category names (my translation) |
| `tests/` | 8 tests on small hand-made tables with known answers |

## Run it

```
pip install -r requirements.txt
pytest
python make_synthetic.py && python run_all.py data_synthetic     # a small made-up file, to try the code
```

The run on the made-up file writes over `results/` and `figures/`. `git checkout results figures` brings the real ones back.

For the real data, download `KuaiRec.zip` from https://zenodo.org/records/18164998 and copy the files of its `data` folder into `data/`. Then:

```
python run_all.py data
```

For section 5, download `KuaiRand-Pure.tar.gz` from https://zenodo.org/records/10439422 and copy the files of its `data` folder into `data_kuairand/`. Then:

```
python random_exposure.py data_kuairand
```

## Limits

- **A sample of videos, counts for the whole app.** The 10,699 videos were chosen because a panel of about 7,000 users watched them. Shares of supply by category describe this sample, not the whole app. The daily counts for each video do cover all users.
- **One app, two months, 2020.** Nothing here is a claim about another app or about today.
- **No experiment in sections 1 to 4.** Every comparison there is observational. A gap between distribution and watch time is a reason to test, not an effect size.
- **Shows and plays are almost the same number.** Videos start playing when they are shown, so there is no click step. Demand is read from watch time, likes, follows and shares.
- **Categories are the app's own labels**, translated by me. 43 videos have none.
- **Section 5 is another sample and another year.** The KuaiRand pool is 7,537 videos uploaded on three days in April 2022, so it says nothing about how age changes a video's exposure. Each video's random rate rests on about 160 shows.
- **Creators.** Most creators have one video in the file, so nothing is said about how a creator's output changes over time.

## Reference

Gao, C., Li, S., Lei, W., Chen, J., Li, B., Jiang, P., He, X., Mao, J., and Chua, T.-S. (2022). KuaiRec: A Fully-observed Dataset and Insights for Evaluating Recommender Systems. CIKM 2022. https://kuairec.com

Gao, C., Li, S., Zhang, Y., Chen, J., Li, B., Lei, W., Jiang, P., and He, X. (2022). KuaiRand: An Unbiased Sequential Recommendation Dataset with Randomly Exposed Videos. CIKM 2022. https://kuairand.com

Both data sets are licensed CC BY-SA 4.0 and are not in this repository.

## License

The code is under the MIT license (see `LICENSE`).
