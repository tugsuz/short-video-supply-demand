-- One row per video and day, with the day as a date and the age of the video on that day.
CREATE OR REPLACE TABLE video_days AS
SELECT d.video_id,
       strptime(d.date::VARCHAR, '%Y%m%d')::DATE                    AS day,
       strptime(d.date::VARCHAR, '%Y%m%d')::DATE - v.upload_day     AS age_days,
       d.show_cnt                                                   AS shows,
       d.play_cnt                                                   AS plays,
       d.play_duration / 1000.0                                     AS watch_seconds,
       d.complete_play_cnt                                          AS complete_plays,
       d.long_time_play_cnt                                         AS long_plays,
       d.short_time_play_cnt                                        AS short_plays,
       d.like_cnt                                                   AS likes,
       d.follow_cnt                                                 AS follows,
       d.share_cnt                                                  AS shares,
       d.comment_cnt                                                AS comments
FROM raw_daily d
JOIN videos v USING (video_id)
WHERE d.show_cnt > 0;

-- The metric tree per day: watch hours = shows x plays per show x seconds per play.
CREATE OR REPLACE TABLE daily_tree AS
SELECT day,
       COUNT(*)                                       AS videos_shown,
       SUM(shows)                                     AS shows,
       SUM(plays) * 1.0 / SUM(shows)                  AS plays_per_show,
       SUM(watch_seconds) / SUM(plays)                AS seconds_per_play,
       SUM(watch_seconds) / 3600.0                    AS watch_hours,
       SUM(complete_plays) * 1.0 / SUM(plays)         AS completion_rate,
       SUM(likes) * 1000.0 / SUM(shows)               AS likes_per_1000_shows,
       SUM(follows) * 1000.0 / SUM(shows)             AS follows_per_1000_shows
FROM video_days
GROUP BY day
ORDER BY day;
