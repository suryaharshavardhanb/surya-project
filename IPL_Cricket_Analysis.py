"""
IPL CRICKET PERFORMANCE ANALYSIS (2008-2026)
ECE181 - Introduction to Python | CA2 Project
Run using RUN_PROJECT.bat on Windows.
The program downloads the real IPL JSON dataset from Cricsheet on first run,
converts it into analysis tables, prints insights, and creates charts/reports.
"""
from __future__ import annotations
import json
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path

try:
    import numpy as np
    import pandas as pd
    import matplotlib.pyplot as plt
except ImportError:
    print("Required libraries are missing. Run: python -m pip install -r requirements.txt")
    input("Press Enter to close...")
    raise SystemExit(1)

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "ipl_json"
OUTPUT_DIR = ROOT / "output"
ZIP_PATH = DATA_DIR / "ipl_json.zip"
DATA_URL = "https://cricsheet.org/downloads/ipl_json.zip"
START_YEAR, END_YEAR = 2008, 2026

DATA_DIR.mkdir(exist_ok=True)
RAW_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)


def download_dataset():
    json_files = list(RAW_DIR.rglob("*.json"))
    if json_files:
        print(f"Found {len(json_files)} downloaded match files.")
        return
    print("\nDownloading real IPL match data from Cricsheet...")
    print("This requires an internet connection and may take a few minutes.")
    request = urllib.request.Request(
        DATA_URL, headers={"User-Agent": "Mozilla/5.0 IPL-CA2-Student-Project"}
    )
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            ZIP_PATH.write_bytes(response.read())
        print("Download complete. Extracting match files...")
        with zipfile.ZipFile(ZIP_PATH, "r") as archive:
            archive.extractall(RAW_DIR)
    except Exception as exc:
        print("\nCould not download the dataset.")
        print("Check your internet connection and try again.")
        print(f"Technical detail: {exc}")
        raise SystemExit(1)
    files = list(RAW_DIR.rglob("*.json"))
    if not files:
        print("The downloaded archive did not contain readable JSON match files.")
        raise SystemExit(1)
    print(f"Extracted {len(files)} match files.")


def get_season_year(match_date):
    return match_date.year


def parse_match(path):
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
        info = obj.get("info", {})
        dates = info.get("dates", [])
        if not dates:
            return None, []
        match_date = datetime.strptime(str(dates[0])[:10], "%Y-%m-%d").date()
        season = get_season_year(match_date)
        if not START_YEAR <= season <= END_YEAR:
            return None, []
        teams = info.get("teams", [])
        outcome = info.get("outcome", {})
        toss = info.get("toss", {})
        winner = outcome.get("winner", "")
        result_type = "Win" if winner else ("Tie/Other" if outcome.get("by") else "No result")
        match_row = {
            "match_id": path.stem, "date": str(match_date), "season": season,
            "venue": info.get("venue", "Unknown"), "city": info.get("city", "Unknown"),
            "team1": teams[0] if len(teams) > 0 else "Unknown",
            "team2": teams[1] if len(teams) > 1 else "Unknown",
            "toss_winner": toss.get("winner", ""), "toss_decision": toss.get("decision", ""),
            "winner": winner, "result_type": result_type,
            "player_of_match": ", ".join(info.get("players_of_match", [])),
            "match_type": info.get("match_type", "T20"),
        }
        delivery_rows = []
        for innings_no, innings in enumerate(obj.get("innings", []), start=1):
            batting_team = innings.get("team", "Unknown")
            bowling_team = next((team for team in teams if team != batting_team), "Unknown")
            for over in innings.get("overs", []):
                over_no = int(over.get("over", 0)) + 1
                for ball_no, delivery in enumerate(over.get("deliveries", []), start=1):
                    batter = delivery.get("batter", "Unknown")
                    bowler = delivery.get("bowler", "Unknown")
                    runs = delivery.get("runs", {})
                    extras = delivery.get("extras", {})
                    wickets = delivery.get("wickets", [])
                    batter_runs = int(runs.get("batter", 0))
                    total_runs = int(runs.get("total", 0))
                    is_wide = "wides" in extras
                    is_noball = "noballs" in extras
                    legal_ball = not (is_wide or is_noball)
                    bowler_runs = total_runs - int(extras.get("byes", 0)) - int(extras.get("legbyes", 0)) - int(extras.get("penalty", 0))
                    wicket_types = [wicket.get("kind", "") for wicket in wickets]
                    dismissed = [wicket.get("player_out", "") for wicket in wickets]
                    bowler_wicket_types = {
                        "bowled", "caught", "caught and bowled", "lbw",
                        "stumped", "hit wicket", "hit the ball twice", "handled the ball"
                    }
                    bowler_wickets = sum(1 for kind in wicket_types if kind in bowler_wicket_types)
                    batter_dismissed = int(any(wicket.get("player_out") == batter for wicket in wickets))
                    non_boundary = runs.get("non_boundary", False)
                    delivery_rows.append({
                        "match_id": path.stem, "season": season, "innings": innings_no,
                        "over": over_no, "ball": ball_no, "batting_team": batting_team,
                        "bowling_team": bowling_team, "batter": batter, "bowler": bowler,
                        "non_striker": delivery.get("non_striker", "Unknown"),
                        "batter_runs": batter_runs, "total_runs": total_runs,
                        "extra_runs": int(runs.get("extras", 0)), "bowler_runs": bowler_runs,
                        "is_legal_ball": int(legal_ball), "is_wide": int(is_wide),
                        "is_noball": int(is_noball),
                        "is_boundary_four": int(batter_runs == 4 and not non_boundary),
                        "is_boundary_six": int(batter_runs == 6 and not non_boundary),
                        "wickets": len(wickets), "batter_dismissed": batter_dismissed,
                        "bowler_wickets": bowler_wickets,
                        "wicket_types": ", ".join(wicket_types),
                        "dismissed_players": ", ".join(dismissed),
                    })
        return match_row, delivery_rows
    except Exception as exc:
        print(f"Skipping unreadable file {path.name}: {exc}")
        return None, []


def load_data():
    match_rows, delivery_rows = [], []
    files = list(RAW_DIR.rglob("*.json"))
    print(f"\nProcessing {len(files)} match files...")
    for index, path in enumerate(files, start=1):
        match_row, rows = parse_match(path)
        if match_row:
            match_rows.append(match_row)
            delivery_rows.extend(rows)
        if index % 100 == 0:
            print(f"  Processed {index}/{len(files)} files")
    if not match_rows or not delivery_rows:
        print("No IPL records were parsed. Please check the downloaded dataset.")
        raise SystemExit(1)
    matches = pd.DataFrame(match_rows).drop_duplicates("match_id")
    balls = pd.DataFrame(delivery_rows)
    matches.to_csv(OUTPUT_DIR / "matches_clean.csv", index=False)
    balls.to_csv(OUTPUT_DIR / "deliveries_clean.csv", index=False)
    return matches, balls


def make_analysis(matches, balls):
    appearances = []
    for _, row in matches.iterrows():
        for team in [row["team1"], row["team2"]]:
            if team and team != "Unknown":
                appearances.append({
                    "season": row["season"], "team": team,
                    "won": int(row["winner"] == team), "match_id": row["match_id"]
                })
    team_df = pd.DataFrame(appearances)
    team_stats = team_df.groupby("team").agg(
        matches=("match_id", "nunique"), wins=("won", "sum")
    )
    team_stats["losses_or_no_result"] = team_stats["matches"] - team_stats["wins"]
    team_stats["win_percentage"] = (
        team_stats["wins"] / team_stats["matches"] * 100
    ).round(2)
    team_stats = team_stats.sort_values(["wins", "win_percentage"], ascending=False)

    batting = balls.groupby("batter").agg(
        runs=("batter_runs", "sum"), fours=("is_boundary_four", "sum"),
        sixes=("is_boundary_six", "sum"), dismissals=("batter_dismissed", "sum")
    )
    balls_faced = balls[balls["is_wide"] == 0].groupby("batter").size()
    batting["balls_faced"] = balls_faced.reindex(batting.index, fill_value=0)
    batting["strike_rate"] = np.where(
        batting["balls_faced"] > 0, batting["runs"] / batting["balls_faced"] * 100, 0
    ).round(2)
    batting["boundary_runs"] = batting["fours"] * 4 + batting["sixes"] * 6
    batting = batting.sort_values("runs", ascending=False)

    bowling = balls.groupby("bowler").agg(
        runs_conceded=("bowler_runs", "sum"),
        legal_balls=("is_legal_ball", "sum"),
        wickets=("bowler_wickets", "sum"),
        innings=("match_id", "nunique")
    )
    bowling["overs"] = (
        bowling["legal_balls"] // 6 + (bowling["legal_balls"] % 6) / 10
    ).round(1)
    bowling["economy"] = np.where(
        bowling["legal_balls"] > 0,
        bowling["runs_conceded"] / bowling["legal_balls"] * 6, 0
    ).round(2)
    bowling = bowling.sort_values(["wickets", "economy"], ascending=[False, True])

    season_stats = matches.groupby("season").agg(
        matches=("match_id", "nunique"), venues=("venue", "nunique")
    ).reset_index()
    runs_by_season = balls.groupby("season")["total_runs"].sum().rename("total_runs")
    season_stats = season_stats.merge(runs_by_season, on="season", how="left")
    season_stats["average_runs_per_match"] = (
        season_stats["total_runs"] / season_stats["matches"]
    ).round(2)
    venue_stats = matches.groupby("venue").agg(
        matches=("match_id", "nunique")
    ).sort_values("matches", ascending=False)

    toss_matches = matches[matches["toss_winner"].astype(str).str.len() > 0]
    toss_matches = toss_matches[toss_matches["winner"].astype(str).str.len() > 0]
    toss_win_rate = (
        (toss_matches["toss_winner"] == toss_matches["winner"]).mean() * 100
        if len(toss_matches) else 0
    )
    team_stats.to_csv(OUTPUT_DIR / "team_analysis.csv")
    batting.to_csv(OUTPUT_DIR / "batting_analysis.csv")
    bowling.to_csv(OUTPUT_DIR / "bowling_analysis.csv")
    season_stats.to_csv(OUTPUT_DIR / "season_analysis.csv", index=False)
    venue_stats.to_csv(OUTPUT_DIR / "venue_analysis.csv")
    return team_stats, batting, bowling, season_stats, venue_stats, toss_win_rate


def save_charts(team_stats, batting, bowling, season_stats, venue_stats):
    plt.style.use("ggplot")
    charts = [
        (team_stats.head(10).sort_values("wins"), "wins", "Top IPL Teams by Total Wins (2008-2026)", "Matches won", "01_top_teams.png"),
        (batting.head(10).sort_values("runs"), "runs", "Top IPL Run Scorers (2008-2026)", "Runs", "02_top_batters.png"),
        (bowling.head(10).sort_values("wickets"), "wickets", "Top IPL Wicket Takers (2008-2026)", "Wickets credited to bowler", "03_top_bowlers.png"),
        (venue_stats.head(10).sort_values("matches"), "matches", "Most Frequently Used IPL Venues", "Matches hosted", "05_top_venues.png"),
    ]
    for frame, column, title, xlabel, filename in charts:
        plt.figure(figsize=(10, 6))
        plt.barh(frame.index, frame[column])
        plt.title(title)
        plt.xlabel(xlabel)
        plt.tight_layout()
        plt.savefig(OUTPUT_DIR / filename, dpi=160)
        plt.close()
    plt.figure(figsize=(10, 5))
    plt.plot(season_stats["season"], season_stats["total_runs"], marker="o")
    plt.title("Total Runs Scored by IPL Season")
    plt.xlabel("Season")
    plt.ylabel("Total runs")
    plt.xticks(season_stats["season"], rotation=45)
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "04_runs_by_season.png", dpi=160)
    plt.close()


def write_summary(matches, balls, team_stats, batting, bowling, season_stats, toss_win_rate):
    total_matches = matches["match_id"].nunique()
    total_deliveries = len(balls)
    top_team = team_stats.index[0] if len(team_stats) else "Not available"
    top_batter = batting.index[0] if len(batting) else "Not available"
    top_bowler = bowling.index[0] if len(bowling) else "Not available"
    top_season = int(season_stats.loc[season_stats["total_runs"].idxmax(), "season"])
    lines = [
        "IPL CRICKET PERFORMANCE ANALYSIS (2008-2026)",
        "ECE181 - Introduction to Python | CA2 Project", "=" * 58, "",
        "DATASET OVERVIEW", f"Matches analysed: {total_matches}",
        f"Ball-by-ball records analysed: {total_deliveries}",
        f"Seasons covered: {matches['season'].min()} to {matches['season'].max()}",
        f"Unique teams in records: {len(set(matches['team1']) | set(matches['team2']))}", "",
        "KEY FINDINGS (calculated from the downloaded dataset)",
        f"Team with the most wins: {top_team} ({int(team_stats.iloc[0]['wins'])} wins)",
        f"Top run scorer: {top_batter} ({int(batting.iloc[0]['runs'])} runs)",
        f"Top wicket taker: {top_bowler} ({int(bowling.iloc[0]['wickets'])} wickets)",
        f"Season with the most aggregate runs: {top_season}",
        f"Toss-winning team also won the match in {toss_win_rate:.2f}% of decided matches with a recorded toss.", "",
        "OUTPUT FILES", "- matches_clean.csv and deliveries_clean.csv: cleaned source tables",
        "- team_analysis.csv, batting_analysis.csv, bowling_analysis.csv",
        "- season_analysis.csv and venue_analysis.csv",
        "- 01_top_teams.png through 05_top_venues.png: charts", "",
        "NOTES", "- Data source: Cricsheet IPL match data (JSON downloads).",
        "- Team names may vary across seasons due to franchise renaming.",
        "- Bowling wickets exclude dismissals not credited to the bowler.",
        "- Balls faced exclude wides and include no-balls, following standard scoring.",
        "- Strike rate is calculated as runs divided by balls faced multiplied by 100.",
    ]
    (OUTPUT_DIR / "project_summary.txt").write_text("\n".join(lines), encoding="utf-8")
    print("\n" + "\n".join(lines))


def main():
    print("=" * 62)
    print("    IPL CRICKET PERFORMANCE ANALYSIS (2008-2026)")
    print("    ECE181 - Introduction to Python | CA2")
    print("=" * 62)
    download_dataset()
    matches, balls = load_data()
    team_stats, batting, bowling, season_stats, venue_stats, toss_win_rate = make_analysis(matches, balls)
    save_charts(team_stats, batting, bowling, season_stats, venue_stats)
    write_summary(matches, balls, team_stats, batting, bowling, season_stats, toss_win_rate)
    print(f"\nAll outputs have been saved in:\n{OUTPUT_DIR}")
    print("\nOpening the output folder...")
    try:
        import os
        os.startfile(OUTPUT_DIR)
    except Exception:
        pass
    input("\nProject completed. Press Enter to close...")


if __name__ == "__main__":
    main()
