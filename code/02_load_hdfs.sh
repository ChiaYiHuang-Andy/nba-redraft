#!/bin/bash

mkdir -p ~/nba/csv
cd ~/nba/csv

for yr in $(seq 1996 2024)
do
    tar -xJf ~/nba/raw/nbastats_$yr.tar.xz
    tail -n +2 nbastats_$yr.csv | sort | uniq > pbp_$yr.csv 
    echo "$yr raw=$(wc -l < nbastats_$yr.csv) clean=$(wc -l < pbp_$yr.csv)" >> ~/nba/clean.log
    hdfs dfs -mkdir -p /user/chia-yi/nba/pbp/season=$yr
    hdfs dfs -put pbp_$yr.csv /user/chia-yi/nba/pbp/season=$yr/
    rm nbastats_$yr.csv pbp_$yr.csv
    echo "loaded $yr"
done

tail -n +2 ~/nba/draft_history.tsv > ~/nba/draft_noheader.tsv
hdfs dfs -mkdir -p /user/chia-yi/nba/draft
hdfs dfs -put ~/nba/draft_noheader.tsv /user/chia-yi/nba/draft/

hdfs dfs -chmod -R 777 /user/chia-yi/nba

cat ~/nba/clean.log
hdfs dfs -ls /user/chia-yi/nba/pbp
hdfs dfs -du -s -h /user/chia-yi/nba/pbp
