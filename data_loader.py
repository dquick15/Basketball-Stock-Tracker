from __future__ import annotations

from pathlib import Path
from typing import BinaryIO

import pandas as pd
import streamlit as st


REQUIRED_COLUMNS = [
    "Player Name",
    "Team",
    "Grade",
    "Position",
    "Event Name",
    "Event Date",
    "Skill Score",
    "Athleticism Score",
    "Basketball IQ Score",
    "Competitive Traits Score",
    "Growth Upside Score",
    "Immediate Impact Score",
    "Overall Score",
]

NUMERIC_COLUMNS = [
    "Skill Score",
    "Athleticism Score",
    "Basketball IQ Score",
    "Competitive Traits Score",
    "Growth Upside Score",
    "Immediate Impact Score",
    "Overall Score",
]

FILTER_COLUMNS = ["Team", "Grade", "Position", "Event Name"]


def _extract_event_start_date(value: object) -> pd.Timestamp:
    if pd.isna(value):
        return pd.NaT

    text = str(value).strip()
    if not text:
        return pd.NaT

    start_date = text.split(" - ", maxsplit=1)[0].strip()
    return pd.to_datetime(start_date, errors="coerce")


def _normalize_aau_workbook(sheets: dict[str, pd.DataFrame]) -> pd.DataFrame:
    evaluations = sheets["Player_Evaluations"].copy()
    events = sheets["Event_Log"].copy()

    evaluations.columns = [str(column).strip() for column in evaluations.columns]
    events.columns = [str(column).strip() for column in events.columns]

    merged = evaluations.merge(events[["Event ID", "Event Name", "Date"]], on="Event ID", how="left")
    normalized = pd.DataFrame(
        {
            "Player Name": merged["Player Name"],
            "Team": merged["Team"],
            "Grade": merged["Level"],
            "Position": merged["Position"],
            "Event Name": merged["Event Name"],
            "Event Date": merged["Date"].map(_extract_event_start_date),
            "Skill Score": merged["Skill (1-5)"],
            "Athleticism Score": merged["Athleticism (1-5)"],
            "Basketball IQ Score": merged["IQ (1-5)"],
            "Competitive Traits Score": merged["Competitive Traits (1-5)"],
            "Growth Upside Score": merged["Growth Upside (1-5)"],
            "Immediate Impact Score": merged["Immediate Impact (1-5)"],
            "Overall Score": merged["Overall Grade"],
        }
    )
    return normalized


def _read_dataframe(source: str | Path | BinaryIO) -> pd.DataFrame:
    if hasattr(source, "name"):
        suffix = Path(source.name).suffix.lower()
    else:
        suffix = Path(source).suffix.lower()

    if suffix == ".csv":
        return pd.read_csv(source)

    if suffix in {".xlsx", ".xls"}:
        sheets = pd.read_excel(source, sheet_name=None)
        normalized_sheet_map = {str(sheet_name).strip(): dataframe for sheet_name, dataframe in sheets.items()}

        if "Player_Evaluations" in normalized_sheet_map and "Event_Log" in normalized_sheet_map:
            return _normalize_aau_workbook(normalized_sheet_map)

        for dataframe in normalized_sheet_map.values():
            candidate = dataframe.copy()
            candidate.columns = [str(column).strip() for column in candidate.columns]
            if all(column in candidate.columns for column in REQUIRED_COLUMNS):
                return candidate

        if normalized_sheet_map:
            return next(iter(normalized_sheet_map.values()))

    raise ValueError("Unsupported file type. Upload a CSV or Excel file.")


def prepare_dataframe(raw_df: pd.DataFrame) -> pd.DataFrame:
    df = raw_df.copy()
    df.columns = [str(column).strip() for column in df.columns]

    missing_columns = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing_columns:
        missing_text = ", ".join(missing_columns)
        raise ValueError(f"Missing required columns: {missing_text}")

    df = df[REQUIRED_COLUMNS].copy()
    df["Event Date"] = pd.to_datetime(df["Event Date"], errors="coerce")

    for column in NUMERIC_COLUMNS:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    for column in ["Player Name", *FILTER_COLUMNS]:
        df[column] = df[column].fillna("Unknown").astype(str).str.strip()
        df.loc[df[column] == "", column] = "Unknown"

    df = df.dropna(subset=["Event Date", "Overall Score"])
    df = df.sort_values(["Player Name", "Event Date", "Event Name"]).reset_index(drop=True)
    return df


@st.cache_data(show_spinner=False)
def load_data_from_path(path: str) -> pd.DataFrame:
    return prepare_dataframe(_read_dataframe(path))


def load_data_from_upload(uploaded_file) -> pd.DataFrame:
    return prepare_dataframe(_read_dataframe(uploaded_file))


def apply_filters(
    df: pd.DataFrame,
    teams: list[str] | None = None,
    grades: list[str] | None = None,
    positions: list[str] | None = None,
    events: list[str] | None = None,
) -> pd.DataFrame:
    filtered_df = df.copy()

    filters = {
        "Team": teams or [],
        "Grade": grades or [],
        "Position": positions or [],
        "Event Name": events or [],
    }

    for column, values in filters.items():
        if values:
            filtered_df = filtered_df[filtered_df[column].isin(values)]

    return filtered_df.reset_index(drop=True)
