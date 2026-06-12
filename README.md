# Basketball Scouting Stock Tracker

Production-ready Streamlit dashboard for tracking basketball prospect stock movement across scouting events.

## Features

- Executive overview with total players, total events, and average player score.
- Top 10 highest-rated players based on each player's latest evaluation.
- Player trend analysis for Overall Score and Growth Upside across time.
- Automatic stock labels: Stock Up, Stable, and Stock Down.
- Interactive filters for Team, Grade, Position, and Event.
- Visuals for top risers, top fallers, and score distribution.
- Modular architecture for loading data, calculating metrics, and rendering the dashboard.

## Project Structure

```text
.
|-- dashboard.py
|-- data_loader.py
|-- metrics.py
|-- requirements.txt
`-- README.md
```

## Expected Data Columns

The dashboard expects the following fields in the scouting export:

- Player Name
- Team
- Grade
- Position
- Event Name
- Event Date
- Skill Score
- Athleticism Score
- Basketball IQ Score
- Competitive Traits Score
- Growth Upside Score
- Immediate Impact Score
- Overall Score

CSV exports are the primary target. Excel files are also supported for convenience.

## Setup

1. Create and activate a virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Place your scouting export in the project root as `scouting_export.csv`, or use the uploader in the sidebar.
4. Start the app:

```bash
streamlit run dashboard.py
```

## Notes

- Stock movement is calculated as the latest Overall Score minus the earliest Overall Score in the active filter context.
- The dashboard automatically falls back to `AAU_Scouting_System.xlsx` if it exists and no upload is provided.
- Rows missing Event Date or Overall Score are excluded during data preparation.
