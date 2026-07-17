-- Business question: how many ISRC recordings does each song have on Spotify?
CREATE OR REPLACE VIEW vw_song_isrc_counts AS
SELECT
    s.song_code,
    s.song_title,
    s.original_artist,
    COUNT(r.isrc) AS isrc_count
FROM songs s
LEFT JOIN recordings r ON s.song_code = r.song_code
GROUP BY s.song_code, s.song_title, s.original_artist;

SELECT * FROM vw_song_isrc_counts ORDER BY isrc_count DESC;
