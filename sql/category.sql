-- Supply and demand by category.
-- Supply: videos and creators. Distribution: shows. Demand: what viewers did with a show.
-- Watch time depends on how long a video is, so each category is compared with what videos
-- of the same length get on average (the expected seconds per show).
CREATE OR REPLACE TABLE length_norms AS
SELECT l.length_group,
       SUM(d.watch_seconds) / SUM(d.shows)       AS seconds_per_show,
       SUM(d.complete_plays) * 1.0 / SUM(d.plays) AS completion_rate
FROM video_days d
JOIN video_length l USING (video_id)
GROUP BY 1;

CREATE OR REPLACE TABLE category_supply_demand AS
WITH per_video AS (
    SELECT v.video_id, v.category, v.author_id, l.length_group,
           SUM(d.shows) AS shows, SUM(d.plays) AS plays, SUM(d.watch_seconds) AS watch_seconds,
           SUM(d.complete_plays) AS complete_plays, SUM(d.likes) AS likes,
           SUM(d.follows) AS follows, SUM(d.shares) AS shares
    FROM video_days d
    JOIN videos v USING (video_id)
    JOIN video_length l USING (video_id)
    GROUP BY 1, 2, 3, 4
),
by_category AS (
    SELECT p.category,
           COUNT(*)                                             AS videos,
           COUNT(DISTINCT p.author_id)                          AS creators,
           SUM(p.shows)                                         AS shows,
           SUM(p.watch_seconds)                                 AS watch_seconds,
           SUM(p.shows * n.seconds_per_show)                    AS expected_watch_seconds,
           SUM(p.complete_plays) * 1.0 / SUM(p.plays)           AS completion_rate,
           SUM(p.likes) * 1000.0 / SUM(p.shows)                 AS likes_per_1000_shows,
           SUM(p.follows) * 1000.0 / SUM(p.shows)               AS follows_per_1000_shows,
           SUM(p.shares) * 1000.0 / SUM(p.shows)                AS shares_per_1000_shows,
           MEDIAN(p.shows)                                      AS median_shows_per_video
    FROM per_video p
    JOIN length_norms n USING (length_group)
    GROUP BY 1
)
SELECT category,
       videos,
       creators,
       videos * 1.0 / SUM(videos) OVER ()                       AS video_share,
       shows * 1.0 / SUM(shows) OVER ()                         AS show_share,
       (shows * 1.0 / SUM(shows) OVER ()) / (videos * 1.0 / SUM(videos) OVER ()) AS shows_per_video_index,
       watch_seconds / shows                                    AS seconds_per_show,
       watch_seconds / expected_watch_seconds                   AS watch_index,
       completion_rate,
       likes_per_1000_shows,
       follows_per_1000_shows,
       shares_per_1000_shows,
       median_shows_per_video
FROM by_category
ORDER BY show_share DESC;
