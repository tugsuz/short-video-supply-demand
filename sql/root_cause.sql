-- Root cause of the largest fall in daily watch hours.
-- A day is compared with the same weekday one week before. The five days from the worst day
-- on are then compared with the same five days of the week before, split by the age of the video.
CREATE OR REPLACE TABLE watch_hours_change AS
SELECT day, watch_hours,
       LAG(watch_hours, 7) OVER (ORDER BY day)                    AS watch_hours_week_before,
       watch_hours / LAG(watch_hours, 7) OVER (ORDER BY day) - 1  AS change
FROM daily_tree;

CREATE OR REPLACE TABLE root_cause_window AS
WITH bounds AS (SELECT MAX(day) AS last_day FROM daily_tree),
worst AS (
    -- the last week of the file is left out: the file thins out there
    SELECT c.day FROM watch_hours_change c, bounds b
    WHERE c.change IS NOT NULL AND c.day <= b.last_day - 7
    ORDER BY c.change LIMIT 1
)
SELECT day AS drop_start, day + 4 AS drop_end, day - 7 AS before_start, day - 3 AS before_end FROM worst;

CREATE OR REPLACE TABLE root_cause_tree AS
SELECT CASE WHEN d.day BETWEEN w.drop_start AND w.drop_end THEN 'drop' ELSE 'week before' END AS period,
       SUM(d.watch_seconds) / 3600.0 / 5          AS watch_hours_per_day,
       SUM(d.shows) / 5.0                         AS shows_per_day,
       SUM(d.plays) * 1.0 / SUM(d.shows)          AS plays_per_show,
       SUM(d.watch_seconds) / SUM(d.plays)        AS seconds_per_play
FROM video_days d, root_cause_window w
WHERE d.day BETWEEN w.drop_start AND w.drop_end OR d.day BETWEEN w.before_start AND w.before_end
GROUP BY 1;

CREATE OR REPLACE TABLE root_cause_by_age AS
SELECT CASE WHEN d.day BETWEEN w.drop_start AND w.drop_end THEN 'drop' ELSE 'week before' END AS period,
       CASE WHEN d.age_days <= 1 THEN '1. new (day 0 or 1)'
            WHEN d.age_days <= 6 THEN '2. 2 to 6 days'
            WHEN d.age_days <= 29 THEN '3. 7 to 29 days'
            ELSE '4. 30 days or more' END                                    AS age_group,
       COUNT(*) / 5.0                                                        AS videos_per_day,
       SUM(d.watch_seconds) / 3600.0 / 5                                     AS watch_hours_per_day,
       SUM(d.watch_seconds) / 3600.0 / COUNT(*)                              AS watch_hours_per_video_day,
       MEDIAN(d.watch_seconds) / 3600.0                                      AS median_watch_hours_per_video_day
FROM video_days d, root_cause_window w
WHERE d.day BETWEEN w.drop_start AND w.drop_end OR d.day BETWEEN w.before_start AND w.before_end
GROUP BY 1, 2
ORDER BY 2, 1;

-- New videos entering per day (uploads seen in the file), for the chart.
CREATE OR REPLACE TABLE uploads_per_day AS
SELECT upload_day AS day, COUNT(*) AS uploads
FROM videos
WHERE upload_day >= (SELECT MIN(day) FROM daily_tree)
GROUP BY 1 ORDER BY 1;
