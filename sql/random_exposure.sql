-- Random exposure against the feed (KuaiRand-Pure).
-- For 17 days the app replaced some feed slots with a video drawn at random from a pool of
-- 7,583 videos. raw_random holds those shows. raw_feed holds what the feed itself chose to
-- show from the same pool to the same users in the same days.
-- Only the main feed tab is used (tab = 1), so both sets of shows come from the same screen.
CREATE OR REPLACE TABLE random_shows AS
SELECT user_id, video_id, is_click, long_view, is_like FROM raw_random WHERE tab = 1;

CREATE OR REPLACE TABLE feed_shows AS
SELECT user_id, video_id, is_click, long_view, is_like FROM raw_feed WHERE tab = 1;

-- Headline rates: what a random viewer does with a video, and what the viewers the feed picked do.
CREATE OR REPLACE TABLE exposure_rates AS
SELECT 'random' AS exposure, COUNT(*) AS shows, COUNT(DISTINCT video_id) AS videos,
       AVG(is_click) AS click_rate, AVG(long_view) AS long_view_rate, AVG(is_like) AS like_rate
FROM random_shows
UNION ALL
SELECT 'feed', COUNT(*), COUNT(DISTINCT video_id), AVG(is_click), AVG(long_view), AVG(is_like)
FROM feed_shows;

-- One row per video of the pool.
CREATE OR REPLACE TABLE pool_videos AS
WITH r AS (
    SELECT video_id, COUNT(*) AS random_shows, AVG(long_view) AS random_long_view, AVG(is_click) AS random_click
    FROM random_shows GROUP BY 1
),
f AS (
    SELECT video_id, COUNT(*) AS feed_shows, AVG(long_view) AS feed_long_view
    FROM feed_shows GROUP BY 1
),
before AS (
    SELECT video_id, COUNT(*) AS feed_shows_before FROM raw_feed_before GROUP BY 1
)
SELECT r.video_id,
       v.video_duration / 1000.0             AS length_seconds,
       CASE WHEN v.video_duration IS NULL THEN '6. length not known'
            WHEN v.video_duration <= 15000 THEN '1. up to 15 s'
            WHEN v.video_duration <= 30000 THEN '2. 15 to 30 s'
            WHEN v.video_duration <= 60000 THEN '3. 30 to 60 s'
            WHEN v.video_duration <= 120000 THEN '4. 60 to 120 s'
            ELSE '5. over 120 s' END          AS length_group,
       r.random_shows, r.random_long_view, r.random_click,
       COALESCE(f.feed_shows, 0)             AS feed_shows,
       f.feed_long_view,
       COALESCE(b.feed_shows_before, 0)      AS feed_shows_before,
       NTILE(10) OVER (ORDER BY r.random_long_view, r.video_id) AS quality_decile
FROM r
JOIN raw_videos v USING (video_id)
LEFT JOIN f USING (video_id)
LEFT JOIN before b USING (video_id);

-- Does the feed send its shows to the videos a random viewer watches? Ten groups of videos
-- by their long view rate under random exposure, and the share of feed shows each group gets.
CREATE OR REPLACE TABLE feed_by_quality AS
SELECT quality_decile,
       COUNT(*)                                        AS videos,
       AVG(random_long_view)                           AS random_long_view,
       SUM(feed_shows)                                 AS feed_shows,
       SUM(feed_shows) * 1.0 / SUM(SUM(feed_shows)) OVER () AS feed_share,
       MEDIAN(feed_shows)                              AS median_feed_shows
FROM pool_videos
GROUP BY 1 ORDER BY 1;

-- The same by video length: share of the pool against share of feed shows.
CREATE OR REPLACE TABLE feed_by_length AS
SELECT length_group,
       COUNT(*)                                        AS videos,
       COUNT(*) * 1.0 / SUM(COUNT(*)) OVER ()          AS pool_share,
       SUM(feed_shows) * 1.0 / SUM(SUM(feed_shows)) OVER () AS feed_share,
       AVG(random_long_view)                           AS random_long_view,
       AVG(random_click)                               AS random_click
FROM pool_videos
GROUP BY 1 ORDER BY 1;

-- How far a rate read from the feed's own log is from the rate under random exposure,
-- for videos the feed showed at least 50 times.
CREATE OR REPLACE TABLE logged_against_random AS
SELECT COUNT(*)                                              AS videos,
       SUM(feed_long_view * feed_shows) / SUM(feed_shows)    AS feed_rate_as_logged,
       AVG(feed_long_view)                                   AS feed_rate_each_video_counted_once,
       AVG(random_long_view)                                 AS random_rate,
       MEDIAN(feed_long_view / NULLIF(random_long_view, 0))  AS median_ratio
FROM pool_videos
WHERE feed_shows >= 50;
