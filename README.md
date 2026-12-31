# Redrafting the NBA — What Is a Draft Pick Actually Worth?

NBA teams trade draft picks like currency, but how well does a pick predict a player's value? This project re-ranks every draft class from 1996 to 2021 by what the players actually produced, using **15.6 million play-by-play events** (29 seasons, 2.5 GB) processed with **Bash, HDFS, MapReduce, Hive/Impala, and PySpark**.

Final project on a self-chosen topic for Big Data and Cloud Computing, Olin Business School, Washington University in St. Louis, Fall 2026.

**[Read the full report (PDF, 10 pages)](docs/Redrafting_the_NBA_Report.pdf)** for the business problem, methodology, and recommendations.

## Key findings

- **Teams beat chance, but miss often.** The No. 1 pick was the best player in his class in 13 of 26 years. 55% of each class's true top five were not top-five picks.
- **Draft accuracy has not improved.** The rank correlation between draft order and actual value averaged 0.683 (1996-2003), 0.700 (2004-2011), and 0.680 (2012-2021).
- **The average value of a pick is predictable; a single player is not.** A log curve explains 96% of the variation in slot averages, but only 45% of the variation between players.
- **No evidence that drafting skill lasts.** A team's surplus value in 1996-2008 did not predict its surplus in 2009-2021 (correlation -0.18).
- **Tanking to last barely pays.** Under the 2019-2026 lottery rules, the worst team's pick is worth only about 9% more than the fifth-worst team's.

![Value curve and bust rate by pick](charts/fig4.png)

![Draft accuracy by class](charts/fig2.png)

![Expected pick value by regular-season finish](charts/fig6.png)

<details>
<summary>More charts</summary>

| Top-k hit rate | Where the true top five were picked |
|---|---|
| ![Top-k hit rate](charts/fig1_left.png) | ![Origin of the true top five](charts/fig1_right.png) |

![Redraft of the 2007 class](charts/fig3.png)

![Surplus value by drafting team](charts/fig5.png)

</details>

## How it works

```
play-by-play files ──Bash──> HDFS (29 season partitions) ──MapReduce──> player-season stats ─┐
                                                                                             ├─> Hive / Impala: joins, checks, SQL analysis
NBA draft history ───────────────────────────────────────────────────────────────────────────┤
                                                                                             └─> PySpark: era adjustment, models, simulation ──> charts
```

**How value is measured:** each player's total Game Score over his first four seasons (the length of a first-round rookie contract), adjusted for differences between seasons. Drafted players who never played count as zero.

| File in `code/` | What it does |
|---|---|
| `01_download.sh` | Downloads the 29 season files |
| `02_load_hdfs.sh` | Removes headers and duplicate rows, loads each season into its own HDFS partition |
| `03_run_mapreduce.sh`, `mapper.py`, `reducer.py` | Hadoop Streaming job: events → player-season stats and Game Score |
| `fetch_draft.py` | Downloads the draft history with `nba_api` |
| `04_hive_tables.sql` | Hive tables, data quality checks, and a first SQL answer to most questions; the same queries in Impala |
| `05_pyspark_analysis.ipynb` | Main analysis: redraft, accuracy, value curve, team surplus, logistic regression, 100,000 simulated lotteries |
| `06_lottery_smoothed.py` | Values the simulated lotteries on the fitted curve, because each slot average rests on only 26 players |
| `07_charts.py` | Draws the charts |

The MapReduce job read 15,627,290 events and wrote 13,971 player-seasons ([job completed](docs/mapreduce_completed.png), [job counters](docs/mapreduce_counters.png)), and Hive reads the events as [29 season partitions](docs/hive_partitions.png). On the shared server, the same full scan by season took [1 min 01 s in Hive](docs/hive_scan_1m01s.png) and [11 s in Impala](docs/impala_scan_11s.png). The account prefix in the table names is hidden in these screenshots.

## Run it

The MapReduce output and the draft history are in `data/`, so the analysis runs on a laptop without Hadoop. It needs Python 3 and Java (for Spark).

```bash
pip install -r requirements.txt
cd code
jupyter nbconvert --to notebook --execute --inplace 05_pyspark_analysis.ipynb
python 06_lottery_smoothed.py
python 07_charts.py
```

To rebuild `data/player_season.tsv` from the raw data, run steps 01 to 03 on a Hadoop cluster (change the HDFS path `/user/chia-yi/nba` to your own). The mapper and reducer also work without Hadoop, for example for one season:

```bash
tail -n +2 nbastats_2023.csv | sort | uniq | python3 mapper.py | sort | python3 reducer.py
```

## Limitations

- Game Score is a box-score measure. It captures defense poorly, and this version weights all rebounds equally.
- The foul count includes technical fouls (about 3% of all fouls). Removing them changes the results only slightly: for example, the top-10 hit rate moves from 56.2% to 56.5%.
- Injured players and international players who arrived late score low, even if the talent was real.
- A pick is credited to the team that made it, not the team that got the player in a trade.
- The lottery result applies to the 2019-2026 rules only.

## Data sources

- Play-by-play: [shufinskiy/nba_data](https://github.com/shufinskiy/nba_data) (Apache-2.0), compiled from stats.nba.com. The raw files are not included here.
- Draft history: NBA stats API via [nba_api](https://github.com/swar/nba_api)
