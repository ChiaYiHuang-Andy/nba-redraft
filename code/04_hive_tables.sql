-- =============================================================
-- 04_hive_tables.sql   Run block by block in the Hive editor (Hue)
-- Tested on CDP 7 / Hive 3. Tables made with CREATE TABLE + LOAD DATA INPATH or
-- CREATE TABLE ... STORED AS TEXTFILE AS SELECT can be read by both Hive and Impala
-- =============================================================

SHOW TABLES;

-- =============================================================
-- 1. Play-by-play: external table, partitioned by season
--    Only the first 7 columns are read. The text descriptions from column 8 on can contain
--    commas; the first 7 have none in all 15.6 million rows, so splitting on commas is safe
-- =============================================================
CREATE EXTERNAL TABLE nba_pbp (
    game_id            STRING,
    eventnum           INT,
    eventmsgtype       INT,
    eventmsgactiontype INT,
    period             INT,
    wctimestring       STRING,
    pctimestring       STRING
)
PARTITIONED BY (season INT)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION '/user/chia-yi/nba/pbp';

-- Let Hive find the 29 folders season=1996 ... season=2024
MSCK REPAIR TABLE nba_pbp;
SHOW PARTITIONS nba_pbp;
SELECT * FROM nba_pbp WHERE season = 2023 LIMIT 5;

-- =============================================================
-- 2. MapReduce output: player x season (tab separated)
--    LOAD DATA INPATH moves the file into Hive (it disappears from its old location),
--    so download part-00000 first (it becomes data/player_season.tsv), then run this block
-- =============================================================
CREATE TABLE nba_player_season (
    player_id  BIGINT,
    season     INT,
    games      INT,
    pts INT, fgm INT, fga INT, fg3m INT, ftm INT, fta INT,
    reb INT, ast INT, stl INT, blk INT, tov INT, pf INT,
    game_score DOUBLE
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY '\t'
STORED AS TEXTFILE;

LOAD DATA INPATH '/user/chia-yi/nba/player_season/part-00000' INTO TABLE nba_player_season;

SELECT COUNT(*) FROM nba_player_season;
SELECT * FROM nba_player_season WHERE player_id = 203999 AND season = 2023;

-- =============================================================
-- 3. Draft history (header already removed with tail -n +2)
-- =============================================================
CREATE TABLE nba_draft (
    person_id         BIGINT,
    player_name       STRING,
    draft_year        INT,
    round_number      INT,
    round_pick        INT,
    overall_pick      INT,
    team_id           BIGINT,
    team_abbreviation STRING,
    organization      STRING,
    organization_type STRING
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY '\t'
STORED AS TEXTFILE;

LOAD DATA INPATH '/user/chia-yi/nba/draft/draft_noheader.tsv' INTO TABLE nba_draft;

SELECT COUNT(*) FROM nba_draft;
SELECT draft_year, player_name, overall_pick, team_abbreviation
FROM nba_draft WHERE draft_year = 2007 AND overall_pick <= 5;

-- =============================================================
-- 4. Data quality checks
-- =============================================================
-- Total events after removing duplicates
SELECT COUNT(*) AS total_events FROM nba_pbp;

-- Events and games per season
SELECT season, COUNT(*) AS events, COUNT(DISTINCT game_id) AS games
FROM nba_pbp
GROUP BY season
ORDER BY season;

-- Duplicates: the same eventnum more than once in a game (should be 0 rows after cleaning)
SELECT game_id, eventnum, COUNT(*) AS c
FROM nba_pbp
GROUP BY game_id, eventnum
HAVING COUNT(*) > 1;

-- Events by type
SELECT eventmsgtype, COUNT(*) AS n
FROM nba_pbp
GROUP BY eventmsgtype
ORDER BY n DESC;

-- Drafted players who never played in an NBA regular-season game
SELECT d.draft_year, COUNT(*) AS picks,
       SUM(CASE WHEN p.player_id IS NULL THEN 1 ELSE 0 END) AS never_played
FROM nba_draft d
LEFT JOIN (SELECT DISTINCT player_id FROM nba_player_season) p
       ON d.person_id = p.player_id
GROUP BY d.draft_year
ORDER BY d.draft_year;

-- =============================================================
-- 5. Analysis table: value of every pick over his first 4 seasons (rookie contract) and career
--    Classes 1996-2021 only (the 2021 class finishes its 4th season in 2024-25)
--    STORED AS TEXTFILE is required: the default is an ACID ORC table, which Impala cannot read
--    The year condition sits in CASE, so the LEFT JOIN only needs an equality
-- =============================================================
CREATE TABLE nba_draft_value STORED AS TEXTFILE AS
SELECT d.person_id, d.player_name, d.draft_year, d.round_number, d.overall_pick,
       d.team_id, d.team_abbreviation, d.organization_type,
       COALESCE(SUM(CASE WHEN p.season BETWEEN d.draft_year AND d.draft_year + 3
                         THEN p.game_score END), 0) AS value4,
       COALESCE(SUM(CASE WHEN p.season BETWEEN d.draft_year AND d.draft_year + 3
                         THEN p.games END), 0) AS games4,
       COALESCE(SUM(p.game_score), 0) AS career_value,
       COUNT(p.season) AS seasons_played
FROM nba_draft d
LEFT JOIN nba_player_season p ON d.person_id = p.player_id
WHERE d.draft_year BETWEEN 1996 AND 2021
GROUP BY d.person_id, d.player_name, d.draft_year, d.round_number, d.overall_pick,
         d.team_id, d.team_abbreviation, d.organization_type;

SELECT COUNT(*) FROM nba_draft_value;

-- =============================================================
-- 6. Research questions
--    Note: these use the raw value4; PySpark uses the era-adjusted value4_adj, so numbers differ slightly
-- =============================================================
-- RQ1a Redraft one class by first-4-season value (change the year for other classes)
SELECT draft_year, player_name, overall_pick,
       RANK() OVER (PARTITION BY draft_year ORDER BY value4 DESC) AS redraft_rank,
       overall_pick - RANK() OVER (PARTITION BY draft_year ORDER BY value4 DESC) AS jump,
       ROUND(value4, 0) AS value4
FROM nba_draft_value
WHERE draft_year = 2007
ORDER BY redraft_rank
LIMIT 15;

-- RQ1b Draft accuracy: share of the original top-k picks who are still top k after the redraft
WITH r AS (
    SELECT draft_year, overall_pick,
           RANK() OVER (PARTITION BY draft_year ORDER BY value4 DESC) AS redraft_rank
    FROM nba_draft_value
)
SELECT 1 AS k, COUNT(*) AS n_players,
       ROUND(AVG(CASE WHEN redraft_rank <= 1 THEN 1.0 ELSE 0.0 END), 3) AS hit_rate
FROM r WHERE overall_pick <= 1
UNION ALL
SELECT 3, COUNT(*), ROUND(AVG(CASE WHEN redraft_rank <= 3 THEN 1.0 ELSE 0.0 END), 3)
FROM r WHERE overall_pick <= 3
UNION ALL
SELECT 5, COUNT(*), ROUND(AVG(CASE WHEN redraft_rank <= 5 THEN 1.0 ELSE 0.0 END), 3)
FROM r WHERE overall_pick <= 5
UNION ALL
SELECT 10, COUNT(*), ROUND(AVG(CASE WHEN redraft_rank <= 10 THEN 1.0 ELSE 0.0 END), 3)
FROM r WHERE overall_pick <= 10
UNION ALL
SELECT 14, COUNT(*), ROUND(AVG(CASE WHEN redraft_rank <= 14 THEN 1.0 ELSE 0.0 END), 3)
FROM r WHERE overall_pick <= 14;

-- RQ1c Correlation between original pick and redraft rank per class (1 = identical order)
WITH r AS (
    SELECT draft_year, overall_pick,
           RANK() OVER (PARTITION BY draft_year ORDER BY value4 DESC) AS redraft_rank
    FROM nba_draft_value
)
SELECT draft_year, ROUND(CORR(overall_pick, redraft_rank), 3) AS rank_corr
FROM r
GROUP BY draft_year
ORDER BY draft_year;

-- RQ2 / RQ3 Pick value curve and bust rate (fewer than 100 games in 4 seasons)
SELECT overall_pick, COUNT(*) AS n,
       ROUND(AVG(value4), 0) AS avg_value4,
       ROUND(PERCENTILE_APPROX(value4, 0.5), 0) AS median_value4,
       ROUND(AVG(CASE WHEN games4 < 100 THEN 1.0 ELSE 0.0 END), 2) AS bust_rate
FROM nba_draft_value
GROUP BY overall_pick
ORDER BY overall_pick;

-- RQ4 Which teams draft best: actual value - average value at the same pick
SELECT team_id, MAX(team_abbreviation) AS team, COUNT(*) AS picks,
       ROUND(AVG(value4 - slot_avg), 1) AS avg_surplus
FROM (
    SELECT *, AVG(value4) OVER (PARTITION BY overall_pick) AS slot_avg
    FROM nba_draft_value
) t
GROUP BY team_id
ORDER BY avg_surplus DESC;

-- RQ5 Background: average surplus for college / international / high-school picks
SELECT organization_type, COUNT(*) AS picks,
       ROUND(AVG(value4 - slot_avg), 1) AS avg_surplus
FROM (
    SELECT *, AVG(value4) OVER (PARTITION BY overall_pick) AS slot_avg
    FROM nba_draft_value
) t
GROUP BY organization_type
ORDER BY avg_surplus DESC;

-- =============================================================
-- 7. Impala (switch to the Impala editor in Hue)
--    Make the Hive tables visible to Impala, then run the same queries to compare run times
--    Impala has no PERCENTILE_APPROX, so use APPX_MEDIAN
-- =============================================================
-- INVALIDATE METADATA nba_pbp;
-- INVALIDATE METADATA nba_player_season;
-- INVALIDATE METADATA nba_draft;
-- INVALIDATE METADATA nba_draft_value;
--
-- SELECT season, COUNT(*) AS events, COUNT(DISTINCT game_id) AS games
-- FROM nba_pbp GROUP BY season ORDER BY season;
--
-- SELECT overall_pick, COUNT(*) AS n, ROUND(AVG(value4), 0) AS avg_value4,
--        ROUND(APPX_MEDIAN(value4), 0) AS median_value4
-- FROM nba_draft_value GROUP BY overall_pick ORDER BY overall_pick;

-- =============================================================
-- 8. Clean up
-- =============================================================
-- DROP TABLE nba_draft_value;
-- DROP TABLE nba_player_season;
-- DROP TABLE nba_draft;
-- DROP TABLE nba_pbp;
