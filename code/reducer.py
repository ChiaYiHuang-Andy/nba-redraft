#!/usr/bin/env python3

import sys

def flush(key, games, tot):
    pid, season = key.split("|")
    pts, fgm, fga, fg3m, ftm, fta, reb, ast, stl, blk, tov, pf = tot
    gmsc = (pts + 0.4 * fgm - 0.7 * fga - 0.4 * (fta - ftm)
            + 0.5 * reb + 0.7 * ast + stl + 0.7 * blk - 0.4 * pf - tov)
    print("\t".join([pid, season, str(len(games))] + [str(x) for x in tot] + [f"{gmsc:.1f}"]))

cur_key, games, tot = None, set(), [0] * 12
for line in sys.stdin:
    try:
        key, val = line.rstrip("\n").split("\t")
        parts = val.split(",")
        game_id, nums = parts[0], [int(x) for x in parts[1:]]
    except ValueError:
        continue
    if key != cur_key:
        if cur_key is not None:
            flush(cur_key, games, tot)
        cur_key, games, tot = key, set(), [0] * 12
    games.add(game_id)
    tot = [a + b for a, b in zip(tot, nums)]
if cur_key is not None:
    flush(cur_key, games, tot)
