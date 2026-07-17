-- Business question: how many YouTube videos does each song have?
CREATE OR REPLACE VIEW vw_song_video_counts AS
SELECT
    s.song_code,
    s.song_title,
    s.original_artist,
    COUNT(v.video_id) AS video_count
FROM songs s
LEFT JOIN youtube_videos v ON s.song_code = v.song_code
GROUP BY s.song_code, s.song_title, s.original_artist;

SELECT * FROM vw_song_video_counts ORDER BY video_count DESC;
