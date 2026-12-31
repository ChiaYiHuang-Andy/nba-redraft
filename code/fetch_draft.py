# =============================================================
# fetch_draft.py  Run on your own computer (stats.nba.com often blocks cloud servers)
# Downloads the NBA draft history to data/draft_history.tsv; copy it to ~/nba/ on the
# Hadoop server before running 02_load_hdfs.sh
# Usage: cd code && python fetch_draft.py
# =============================================================
from nba_api.stats.endpoints import drafthistory

df = drafthistory.DraftHistory(league_id="00").get_data_frames()[0]

cols = ["PERSON_ID", "PLAYER_NAME", "SEASON", "ROUND_NUMBER", "ROUND_PICK",
        "OVERALL_PICK", "TEAM_ID", "TEAM_ABBREVIATION", "ORGANIZATION",
        "ORGANIZATION_TYPE"]
df = df[cols]
df = df[df["SEASON"].astype(int) >= 1996]           # 1996 and later drafts only

# Remove tabs and line breaks inside text columns so the TSV splits correctly
for c in ["PLAYER_NAME", "ORGANIZATION", "ORGANIZATION_TYPE"]:
    df[c] = df[c].fillna("").astype(str).str.replace(r"[\t\r\n]", " ", regex=True)

df.to_csv("../data/draft_history.tsv", sep="\t", index=False)
print(df.shape)
print(df.head())
print(df.isna().sum())
