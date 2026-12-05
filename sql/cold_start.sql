-- Cold start: what happens to a video in its first days.
-- Only videos uploaded inside the window and early enough to be followed for 14 days.
CREATE OR REPLACE TABLE cold_start_videos AS
WITH bounds AS (SELECT MIN(day) AS first_day, MAX(day) AS last_day FROM video_days)
SELECT v.video_id, v.category, v.upload_day
FROM videos v, bounds b
WHERE v.upload_day >= b.first_day AND v.upload_day + 14 <= b.last_day;

-- Shows by age, for each video (days without a row count as zero).
CREATE OR REPLACE TABLE cold_start_days AS
SELECT c.video_id, a.age_days,
       COALESCE(d.shows, 0)           AS shows,
       COALESCE(d.watch_seconds, 0)   AS watch_seconds,
       COALESCE(d.likes, 0)           AS likes,
       COALESCE(d.plays, 0)           AS plays,
       COALESCE(d.complete_plays, 0)  AS complete_plays
FROM cold_start_videos c
CROSS JOIN (SELECT UNNEST(range(0, 15)) AS age_days) a
LEFT JOIN video_days d ON d.video_id = c.video_id AND d.age_days = a.age_days;

-- The curve: share of a video's first 14 days of shows that arrives on each day of age.
CREATE OR REPLACE TABLE cold_start_curve AS
WITH totals AS (
    SELECT video_id, SUM(shows) AS total FROM cold_start_days GROUP BY 1 HAVING SUM(shows) > 0
)
SELECT d.age_days,
       COUNT(*)                                    AS videos,
       SUM(d.shows) * 1.0 / SUM(t.total)           AS share_of_all_shows,
       MEDIAN(d.shows * 1.0 / t.total)             AS median_share_of_own_shows,
       MEDIAN(d.shows)                             AS median_shows,
       quantile_cont(d.shows, 0.9)                 AS p90_shows
FROM cold_start_days d JOIN totals t USING (video_id)
GROUP BY 1 ORDER BY 1;

-- Does later distribution follow early response?
-- Early: days 0 and 1. Later: days 2 to 14. Videos are grouped by how many shows they got
-- early (five groups), and inside each group by early watch time against videos of the same
-- length (three groups). If distribution follows response, the top third should get more
-- shows later than the bottom third in every row.
CREATE OR REPLACE TABLE cold_start_follow AS
WITH early AS (
    SELECT d.video_id,
           SUM(d.shows) FILTER (WHERE d.age_days <= 1)          AS early_shows,
           SUM(d.watch_seconds) FILTER (WHERE d.age_days <= 1)  AS early_seconds,
           SUM(d.likes) FILTER (WHERE d.age_days <= 1)          AS early_likes,
           SUM(d.shows) FILTER (WHERE d.age_days >= 2)          AS later_shows
    FROM cold_start_days d GROUP BY 1
),
scored AS (
    SELECT e.*, e.early_seconds / (e.early_shows * n.seconds_per_show) AS early_watch_index,
           e.early_likes * 1000.0 / e.early_shows                      AS early_likes_per_1000
    FROM early e
    JOIN video_length l USING (video_id)
    JOIN length_norms n USING (length_group)
    WHERE e.early_shows >= 1000
),
grouped AS (
    SELECT *, NTILE(5) OVER (ORDER BY early_shows, video_id) AS early_shows_group FROM scored
),
thirds AS (
    SELECT *,
           NTILE(3) OVER (PARTITION BY early_shows_group ORDER BY early_watch_index, video_id)    AS watch_third,
           NTILE(3) OVER (PARTITION BY early_shows_group ORDER BY early_likes_per_1000, video_id) AS likes_third
    FROM grouped
)
SELECT early_shows_group,
       COUNT(*)                                                    AS videos,
       MEDIAN(early_shows)                                         AS median_early_shows,
       MEDIAN(later_shows) FILTER (WHERE watch_third = 1)          AS later_shows_low_watch,
       MEDIAN(later_shows) FILTER (WHERE watch_third = 3)          AS later_shows_high_watch,
       MEDIAN(later_shows) FILTER (WHERE likes_third = 1)          AS later_shows_low_likes,
       MEDIAN(later_shows) FILTER (WHERE likes_third = 3)          AS later_shows_high_likes
FROM thirds
GROUP BY 1 ORDER BY 1;
