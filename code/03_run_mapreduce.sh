#!/bin/bash

hdfs dfs -rm -r /user/chia-yi/nba/player_season

hadoop jar /opt/cloudera/hadoop-streaming-3.0.0-cdh6.2.0.jar \
        -Dmapred.reduce.tasks=1 \
        -input "/user/chia-yi/nba/pbp/season=*" \
        -output /user/chia-yi/nba/player_season \
        -file mapper.py \
        -file reducer.py \
        -mapper "python3 mapper.py" \
        -reducer "python3 reducer.py"

hdfs dfs -chmod -R 777 /user/chia-yi/nba/player_season
hdfs dfs -cat /user/chia-yi/nba/player_season/part-00000 | head -5
hdfs dfs -cat /user/chia-yi/nba/player_season/part-00000 | wc -l
