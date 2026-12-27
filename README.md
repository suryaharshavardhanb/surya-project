# IPL Cricket Performance Analysis (2008–2026)

ECE181 – Introduction to Python (CA2) project. This Python application downloads IPL ball-by-ball JSON data from [Cricsheet](https://cricsheet.org/downloads/) on first run, parses match and delivery records, calculates team/player/season/venue statistics, and exports CSV tables, charts, and a text summary.

## Features
- Downloads and extracts the IPL JSON archive automatically.
- Builds match-level and ball-by-ball datasets.
- Calculates team wins and win percentage, batter runs and strike rate, bowler wickets and economy, season totals, venue counts, and toss-to-win rate.
- Exports cleaned and aggregated CSV files, five Matplotlib charts, and `project_summary.txt` in the `output/` folder.

## Requirements
- Python 3.10 or newer
- Internet connection for the first dataset download

## Run on Windows
1. Install Python and ensure it is available on PATH.
2. Double-click `RUN_PROJECT.bat`, or run:
   ```powershell
   python -m pip install -r requirements.txt
   python IPL_Cricket_Analysis.py
   ```
3. The program creates `data/` and `output/` automatically. The first run may take a few minutes while data downloads and extracts.

## Project structure
```text
IPL-Cricket-Performance-Analysis/
├── IPL_Cricket_Analysis.py
├── requirements.txt
├── RUN_PROJECT.bat
├── README.md
├── data/       # downloaded dataset (created at runtime; not committed)
└── output/     # CSV reports, charts and summary (created at runtime)
```

## Data source
Cricsheet IPL JSON downloads: https://cricsheet.org/downloads/

## Notes
Historical franchise names may differ between seasons. The analysis uses the names supplied in the source data; renamed franchises are not automatically merged.
