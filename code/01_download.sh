#!/bin/bash

BASE=https://github.com/shufinskiy/nba_data/raw/main/datasets

mkdir -p ~/nba/raw
cd ~/nba/raw

for yr in $(seq 1996 2024)
do
    wget -q $BASE/nbastats_$yr.tar.xz && \
    echo "$(date) downloaded nbastats_$yr.tar.xz" >> ~/nba/download.log
done

ls -lh ~/nba/raw
ls ~/nba/raw | wc -l
