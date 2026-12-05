-- One row per video. Ads are left out. The length of a video is taken from its daily rows.
CREATE OR REPLACE TABLE videos AS
SELECT d.video_id,
       ANY_VALUE(d.author_id)                          AS author_id,
       MIN(d.upload_dt)                                AS upload_day,
       ANY_VALUE(d.upload_type)                        AS upload_type,
       MAX(d.video_duration) / 1000.0                  AS length_seconds,
       COALESCE(ANY_VALUE(c.category), 'Unknown')      AS category
FROM raw_daily d
LEFT JOIN raw_categories c USING (video_id)
WHERE d.video_type = 'NORMAL'
GROUP BY d.video_id;

-- Length groups, used to compare videos of similar length.
CREATE OR REPLACE TABLE video_length AS
SELECT video_id,
       CASE WHEN length_seconds IS NULL THEN 'unknown'
            WHEN length_seconds <= 7  THEN '0 to 7 s'
            WHEN length_seconds <= 12 THEN '7 to 12 s'
            WHEN length_seconds <= 20 THEN '12 to 20 s'
            WHEN length_seconds <= 40 THEN '20 to 40 s'
            WHEN length_seconds <= 90 THEN '40 to 90 s'
            ELSE 'over 90 s' END AS length_group
FROM videos;
