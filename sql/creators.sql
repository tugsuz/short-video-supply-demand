-- Exposure by creator, ranked from the largest down, with running shares for a Lorenz curve.
CREATE OR REPLACE TABLE creator_exposure AS
WITH per_creator AS (
    SELECT v.author_id, COUNT(DISTINCT v.video_id) AS videos, SUM(d.shows) AS shows,
           SUM(d.follows) AS follows, SUM(d.watch_seconds) AS watch_seconds
    FROM video_days d JOIN videos v USING (video_id)
    GROUP BY 1
)
SELECT author_id, videos, shows, follows, watch_seconds,
       ROW_NUMBER() OVER (ORDER BY shows DESC)                                   AS rank,
       ROW_NUMBER() OVER (ORDER BY shows DESC) * 1.0 / COUNT(*) OVER ()          AS creator_share,
       SUM(shows) OVER (ORDER BY shows DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
           * 1.0 / SUM(shows) OVER ()                                            AS cumulative_show_share
FROM per_creator;

-- The same ranking for single videos.
CREATE OR REPLACE TABLE video_exposure AS
WITH per_video AS (
    SELECT video_id, SUM(shows) AS shows FROM video_days GROUP BY 1
)
SELECT video_id, shows,
       ROW_NUMBER() OVER (ORDER BY shows DESC) * 1.0 / COUNT(*) OVER ()          AS video_share,
       SUM(shows) OVER (ORDER BY shows DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
           * 1.0 / SUM(shows) OVER ()                                            AS cumulative_show_share
FROM per_video;

-- Concentration day by day: the share of the day's shows that goes to the top 1 percent of
-- the videos shown that day.
CREATE OR REPLACE TABLE daily_concentration AS
WITH ranked AS (
    SELECT day, shows,
           PERCENT_RANK() OVER (PARTITION BY day ORDER BY shows DESC) AS pr
    FROM video_days
)
SELECT day,
       SUM(shows) FILTER (WHERE pr <= 0.01) * 1.0 / SUM(shows) AS top_1_percent_share,
       SUM(shows) FILTER (WHERE pr <= 0.10) * 1.0 / SUM(shows) AS top_10_percent_share
FROM ranked GROUP BY 1 ORDER BY 1;
