# 06_lottery_smoothed.py  Values the simulated lotteries on the fitted curve (RQ6)
# Same 100,000 lotteries as Part 7 of 05_pyspark_analysis (same seeds), valued two ways:
# on the fitted log curve and on raw slot averages (26 players per slot, noisy).
# 07_charts.py draws the figure from the CSV written here.
# Usage: python3 06_lottery_smoothed.py
import math
import os
import random
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ODDS = [140, 140, 140, 125, 105, 90, 75, 60, 45, 30, 20, 15, 10, 5]   # 2019-2026 rules
raw_value = pd.read_csv(f"{HERE}/output/pick_value_curve.csv").set_index("OVERALL_PICK").avg_value4_adj
fit_value = {k: 3881.74 - 904.36 * math.log(k) for k in range(1, 15)}  # player-level regression, Part 4
N = 100_000
raw, fit = [0.0] * 14, [0.0] * 14
for seed in range(N):
    rng, teams, weights, top4 = random.Random(seed), list(range(1, 15)), ODDS[:], []
    for _ in range(4):
        i = teams.index(rng.choices(teams, weights=weights)[0])
        top4.append(teams.pop(i))
        weights.pop(i)
    for pick, team in enumerate(top4 + teams, 1):
        raw[team - 1] += raw_value[pick] / N
        fit[team - 1] += fit_value[pick] / N
out = pd.DataFrame({"record_rank": range(1, 15), "fitted_value": fit, "raw_value": raw})
out.to_csv(f"{HERE}/output/lottery_expected_value_smoothed.csv", index=False)
print(out.round(1).to_string(index=False))
