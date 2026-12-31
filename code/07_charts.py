# 07_charts.py  Draws every figure
# Input : code/output/*.csv (05_pyspark_analysis, 06_lottery_smoothed)   Output: charts/*.png
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter, StrMethodFormatter
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
INK, INK2, GRID, GRAY = "#0b0b0b", "#52514e", "#e1e0d9", "#c3c2b7"
BLUE, ORANGE, AQUA, RED = "#2a78d6", "#eb6834", "#1baf7a", "#e34948"
plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 7.5,
                     "axes.edgecolor": GRAY, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
                     "axes.titlesize": 9, "axes.titleweight": "bold", "axes.titlelocation": "left",
                     "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6})


def read(name):
    return pd.read_csv(f"{HERE}/output/{name}.csv")


def save(fig, name):
    fig.savefig(f"{HERE}/../charts/{name}.png", dpi=300)
    plt.close(fig)


def grid(ax, axis="y"):
    ax.grid(axis=axis, color=GRID, lw=0.6, zorder=0)
    ax.set_axisbelow(True)


# Figure 1 left: top-k hit rate vs. a random guess
d = read("redraft_accuracy_topk")
fig, ax = plt.subplots(figsize=(3.2, 2.1), layout="constrained")
x = np.arange(len(d))
for off, col, color, lab in ((-0.19, "hit_rate", BLUE, "Teams' picks"), (0.19, "random_baseline", GRAY, "Random guess")):
    ax.bar(x + off, d[col], 0.36, color=color, label=lab, zorder=3)
    for xi, v in zip(x, d[col]):
        ax.text(xi + off, v + 0.012, f"{v:.0%}", ha="center", color=INK, fontsize=6.5)
ax.set_xticks(x, ["No. 1"] + [f"Top {k}" for k in d.k[1:]])
ax.set_ylim(0, 0.8)
ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
ax.set_title("Better than chance, wrong half the time")
ax.legend(loc="upper left", ncol=2, fontsize=6.5, handlelength=1, columnspacing=1)
grid(ax)
save(fig, "fig1_left")

# Figure 1 right: original slot of each class's true top five
d = read("top5_origin")
fig, ax = plt.subplots(figsize=(3.2, 2.1), layout="constrained")
y = np.arange(len(d))[::-1]
ax.barh(y, d.share, 0.6, color=["#1c5cab", "#2a78d6", "#5598e7", "#86b6ef"], zorder=3)
for yi, r in zip(y, d.itertuples()):
    ax.text(r.share + 0.01, yi, f"{r.share:.0%} ({r.count})", va="center", color=INK)
ax.set_yticks(y, ["Picks 1-5", "Picks 6-14", "Picks 15-30", "Round 2"])
ax.set_xlim(0, 0.58)
ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
ax.set_title("Where the true top five were picked")
grid(ax, "x")
save(fig, "fig1_right")

# Figure 2: Spearman correlation by class, with era averages
d = read("redraft_spearman_by_year")
fig, ax = plt.subplots(figsize=(6.4, 2.1), layout="constrained")
ax.plot(d.draft_year, d.spearman, color=GRAY, lw=1.1, zorder=2)
for (era, e), c in zip(d.groupby("era", sort=False), (BLUE, ORANGE, AQUA)):
    m = e.spearman.mean()
    ax.scatter(e.draft_year, e.spearman, s=20, color=c, edgecolor="white", lw=0.7, zorder=4, label=f"{era} (mean {m:.3f})")
    ax.hlines(m, e.draft_year.min() - 0.3, e.draft_year.max() + 0.3, color=c, lw=1.6, zorder=3)
for i, dy in ((d.spearman.idxmax(), 5), (d.spearman.idxmin(), -11)):
    ax.annotate(f"{d.draft_year[i]}: {d.spearman[i]:.2f}", (d.draft_year[i], d.spearman[i]), xytext=(0, dy),
                textcoords="offset points", ha="center", color=INK2)
ax.set_ylim(0.5, 0.95)
ax.set_xticks(range(1996, 2022, 5))
ax.set_ylabel("Spearman correlation")
ax.set_title("Draft accuracy has not improved in 26 years")
ax.legend(loc="upper center", ncol=3, handletextpad=0.1)
grid(ax)
save(fig, "fig2")

# Figure 3: slope chart of the 2007 class
d = read("redraft")
c = d[(d.draft_year == 2007) & ((d.OVERALL_PICK <= 30) | (d.redraft_rank <= 30))]
focus = {"Greg Oden": RED, "Kevin Durant": BLUE, "Marc Gasol": AQUA}
fig, ax = plt.subplots(figsize=(5.0, 2.9), layout="constrained")
for r in c.itertuples():
    col = focus.get(r.PLAYER_NAME)
    ax.plot([0, 1], [r.OVERALL_PICK, r.redraft_rank], color=col or GRAY, lw=2 if col else 0.6, zorder=4 if col else 2,
            marker="o" if col else None, ms=4)
    if col:
        dy = {"Greg Oden": -1.5, "Kevin Durant": 1.7}.get(r.PLAYER_NAME, 0)
        ax.text(-0.03, r.OVERALL_PICK + dy, f"{r.PLAYER_NAME}  #{r.OVERALL_PICK}", ha="right", va="center", color=INK)
        ax.text(1.03, r.redraft_rank, f"#{r.redraft_rank}  {r.PLAYER_NAME}", ha="left", va="center", color=INK)
ax.set_ylim(60, -2)
ax.set_xlim(-0.42, 1.38)
ax.set_xticks([0, 1], ["Actual pick", "Rank by actual value"])
ax.xaxis.tick_top()
ax.tick_params(length=0)
ax.set_yticks([])
ax.spines[:].set_visible(False)
ax.set_title("2007: Durant goes first, Oden falls to 27th")
save(fig, "fig3")

# Figure 4: value curve and bust rate
d = read("pick_value_curve")
b, a = np.polyfit(np.log(d.OVERALL_PICK), d.avg_value4_adj, 1, w=np.sqrt(d.n))     # = player-level OLS
fig, (ax, bx) = plt.subplots(2, 1, figsize=(6.4, 3.0), sharex=True, layout="constrained", height_ratios=[1.5, 1])
xs = np.linspace(1, 60, 300)
ax.plot(xs, a + b * np.log(xs), color=ORANGE, lw=1.5, zorder=3, label=f"Fit: {a:,.0f} − {-b:,.0f} × ln(pick)")
ax.scatter(d.OVERALL_PICK, d.avg_value4_adj, s=13, color=BLUE, edgecolor="white", lw=0.5, zorder=4, label="Average at each pick")
ax.set_ylim(0, 4200)
ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
ax.set_ylabel("Avg. 4-season value")
ax.set_title("Value falls on a log curve while bust risk climbs")
ax.legend(loc="upper right")
bx.bar(d.OVERALL_PICK, d.bust_rate, 0.72, color=BLUE, zorder=3)
bx.axvline(30.5, color=GRAY, lw=0.8)
bx.text(30.9, 0.98, "Second round", color=INK2, va="top")
bx.set_ylim(0, 1.05)
bx.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
bx.set_ylabel("Bust rate")
bx.set_xlabel("Overall pick")
bx.set_xlim(0, 61)
bx.set_xticks([1, 5, 10, 14, 20, 30, 40, 50, 60])
grid(ax)
grid(bx)
save(fig, "fig4")

# Figure 5: surplus value by drafting team
d = read("team_draft_skill").sort_values("avg_surplus", ascending=False)
fig, ax = plt.subplots(figsize=(6.4, 2.1), layout="constrained")
ax.bar(d.team, d.avg_surplus, 0.7, color=[BLUE if v >= 0 else RED for v in d.avg_surplus], zorder=3)
for i in (0, 29):
    v = d.avg_surplus.iloc[i]
    ax.text(i, v + (8 if v > 0 else -8), f"{v:+.0f}".replace("-", "−"), ha="center", va="bottom" if v > 0 else "top", color=INK, fontsize=6.5)
ax.axhline(0, color=INK2, lw=0.7)
ax.set_ylim(-280, 240)
ax.tick_params(axis="x", labelsize=6, length=0)
ax.set_xlim(-0.7, 29.7)
ax.set_ylabel("Avg. surplus per pick")
ax.set_title("Surplus value over the slot average, by drafting team")
grid(ax)
save(fig, "fig5")

# Figure 6: lottery expected value
d = read("lottery_expected_value_smoothed")
fig, ax = plt.subplots(figsize=(6.4, 2.1), layout="constrained")
ax.bar(d.record_rank, d.fitted_value, 0.8, color=BLUE, zorder=3, label="Fitted log curve")
ax.scatter(d.record_rank, d.raw_value, s=18, color=ORANGE, edgecolor="white", lw=0.7, zorder=4, label="Raw slot averages")
for i in (0, 4, 9, 10):
    ax.text(i + 1, d.fitted_value[i] / 2, f"{d.fitted_value[i]:,.0f}", ha="center", color="white", zorder=5)
ax.set_xticks(d.record_rank)
ax.set_ylim(0, 3700)
ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
ax.set_xlabel("Regular-season finish (1 = worst record)")
ax.set_ylabel("Expected value")
ax.set_title("Tanking to last barely pays, and value declines gradually")
ax.legend(loc="upper right", ncol=2)
grid(ax)
save(fig, "fig6")
