#!/usr/bin/env python3

import sys
import csv

# PTS, FGM, FGA, FG3M, FTM, FTA, REB, AST, STL, BLK, TOV, PF
def emit(pid, season, game_id, idx, n=1):
    if pid in ("", "0"):
        return
    v = [0] * 12
    v[idx] = n
    print(f"{pid}|{season}\t{game_id}," + ",".join(map(str, v)))

PTS, FGM, FGA, FG3M, FTM, FTA, REB, AST, STL, BLK, TOV, PF = range(12)

reader = csv.reader(sys.stdin)
for f in reader:
    if len(f) < 34 or f[0] == "GAME_ID":
        continue
    game_id = f[0].zfill(10)
    if not game_id.isdigit() or game_id[2] != "2":
        continue
    yy = int(game_id[3:5])
    season = 2000 + yy if yy < 90 else 1900 + yy
    etype = f[2]
    desc = (f[7] + " " + f[8] + " " + f[9]).upper()
    p1, p1type = f[13], f[12]
    p2, p3 = f[20], f[27]

    if etype == "1":
        three = "3PT" in desc
        emit(p1, season, game_id, FGM)
        emit(p1, season, game_id, FGA)
        emit(p1, season, game_id, PTS, 3 if three else 2)
        if three:
            emit(p1, season, game_id, FG3M)
        if p2 not in ("", "0"):
            emit(p2, season, game_id, AST)
    elif etype == "2":
        emit(p1, season, game_id, FGA)
        if p3 not in ("", "0"):
            emit(p3, season, game_id, BLK)
    elif etype == "3":
        emit(p1, season, game_id, FTA)
        if "MISS" not in desc:
            emit(p1, season, game_id, FTM)
            emit(p1, season, game_id, PTS)
    elif etype == "4" and p1type in ("4", "5"):
        emit(p1, season, game_id, REB)
    elif etype == "5":
        if p1type in ("4", "5"):
            emit(p1, season, game_id, TOV)
        if p2 not in ("", "0"):
            emit(p2, season, game_id, STL)
    elif etype == "6" and p1type in ("4", "5"):
        emit(p1, season, game_id, PF)
