from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from data_loader import apply_filters, load_data_from_path, load_data_from_upload
from metrics import (
    get_dashboard_overview,
    get_top_fallers,
    get_top_players,
    get_top_risers,
    stock_movement_for_player,
)


st.set_page_config(
    page_title="Basketball Scouting Stock Tracker",
    page_icon="🏀",
    layout="wide",
)


DEFAULT_DATA_FILES = [
    Path("scouting_export.csv"),
    Path("AAU_Scouting_System.xlsx"),
]


def format_stock_delta(delta: float) -> str:
    return f"{delta:+.2f}"


def find_default_data_file() -> Path | None:
    for path in DEFAULT_DATA_FILES:
        if path.exists():
            return path
    return None


def load_dashboard_data() -> tuple[pd.DataFrame, str]:
    uploaded_file = st.sidebar.file_uploader(
        "Upload scouting export",
        type=["csv", "xlsx", "xls"],
        help="Upload a CSV export from your scouting database. Excel files are also supported.",
    )

    if uploaded_file is not None:
        return load_data_from_upload(uploaded_file), uploaded_file.name

    default_file = find_default_data_file()
    if default_file is not None:
        return load_data_from_path(str(default_file)), default_file.name

    raise FileNotFoundError(
        "No data file found. Upload a scouting export or add scouting_export.csv to the project root."
    )


def render_metric_cards(df: pd.DataFrame) -> None:
    overview = get_dashboard_overview(df)
    top_players = get_top_players(df)

    card_one, card_two, card_three = st.columns(3)
    card_one.metric("Total Players Tracked", overview["total_players"])
    card_two.metric("Total Events Tracked", overview["total_events"])
    card_three.metric("Average Player Score", f"{overview['average_player_score']:.2f}")

    st.subheader("Top 10 Highest-Rated Players")
    st.dataframe(top_players, use_container_width=True, hide_index=True)


def render_overview_charts(df: pd.DataFrame) -> None:
    riser_col, faller_col = st.columns(2)

    with riser_col:
        st.subheader("Top Risers")
        risers = get_top_risers(df)
        if risers.empty:
            st.info("Not enough data to calculate stock movement.")
        else:
            fig = px.bar(
                risers.sort_values("Stock Movement", ascending=True),
                x="Stock Movement",
                y="Player Name",
                color="Stock Label",
                orientation="h",
                text="Stock Movement",
                color_discrete_map={"Stock Up": "#1f7a1f", "Stable": "#b58900", "Stock Down": "#b22222"},
            )
            fig.update_traces(texttemplate="%{text:+.2f}", textposition="outside")
            fig.update_layout(margin=dict(l=0, r=20, t=20, b=0), showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

    with faller_col:
        st.subheader("Top Fallers")
        fallers = get_top_fallers(df)
        if fallers.empty:
            st.info("Not enough data to calculate stock movement.")
        else:
            fig = px.bar(
                fallers.sort_values("Stock Movement", ascending=False),
                x="Stock Movement",
                y="Player Name",
                color="Stock Label",
                orientation="h",
                text="Stock Movement",
                color_discrete_map={"Stock Up": "#1f7a1f", "Stable": "#b58900", "Stock Down": "#b22222"},
            )
            fig.update_traces(texttemplate="%{text:+.2f}", textposition="outside")
            fig.update_layout(margin=dict(l=0, r=20, t=20, b=0), showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

    st.subheader("Overall Score Distribution")
    histogram = px.histogram(
        df,
        x="Overall Score",
        nbins=20,
        color_discrete_sequence=["#1f4e79"],
        opacity=0.85,
    )
    histogram.update_layout(bargap=0.08, margin=dict(l=0, r=0, t=20, b=0))
    st.plotly_chart(histogram, use_container_width=True)


def render_player_trend_analysis(df: pd.DataFrame) -> None:
    st.subheader("Player Trend Analysis")

    player_name = st.selectbox("Select a player", options=sorted(df["Player Name"].unique()))
    player_df = df[df["Player Name"] == player_name].sort_values(["Event Date", "Event Name"])

    stock_summary = stock_movement_for_player(player_df)
    metric_one, metric_two, metric_three, metric_four = st.columns(4)
    metric_one.metric("Starting Score", f"{stock_summary['starting_score']:.2f}")
    metric_two.metric("Current Score", f"{stock_summary['current_score']:.2f}")
    metric_three.metric("Stock Movement", format_stock_delta(float(stock_summary["stock_movement"])))
    metric_four.metric("Stock Label", str(stock_summary["stock_label"]))

    overall_fig = px.line(
        player_df,
        x="Event Date",
        y="Overall Score",
        color_discrete_sequence=["#0d3b66"],
        markers=True,
        hover_data=["Event Name", "Team", "Grade", "Position"],
        title=f"Overall Score Trend: {player_name}",
    )
    overall_fig.update_layout(margin=dict(l=0, r=0, t=60, b=0))

    upside_fig = px.line(
        player_df,
        x="Event Date",
        y="Growth Upside Score",
        color_discrete_sequence=["#ee964b"],
        markers=True,
        hover_data=["Event Name", "Team", "Grade", "Position"],
        title=f"Growth Upside Trend: {player_name}",
    )
    upside_fig.update_layout(margin=dict(l=0, r=0, t=60, b=0))

    chart_one, chart_two = st.columns(2)
    chart_one.plotly_chart(overall_fig, use_container_width=True)
    chart_two.plotly_chart(upside_fig, use_container_width=True)

    st.caption("Stock movement is calculated as the latest Overall Score minus the earliest Overall Score in the active filter context.")


def render_sidebar_filters(df: pd.DataFrame) -> pd.DataFrame:
    st.sidebar.header("Filters")

    teams = st.sidebar.multiselect("Team", options=sorted(df["Team"].dropna().unique()))
    grades = st.sidebar.multiselect("Grade", options=sorted(df["Grade"].dropna().unique()))
    positions = st.sidebar.multiselect("Position", options=sorted(df["Position"].dropna().unique()))
    events = st.sidebar.multiselect("Event", options=sorted(df["Event Name"].dropna().unique()))

    return apply_filters(df, teams=teams, grades=grades, positions=positions, events=events)


def main() -> None:
    st.title("Basketball Scouting Stock Tracker Dashboard")
    st.write("Track player performance, identify stock movement, and compare evaluation trends across events.")

    try:
        base_df, source_name = load_dashboard_data()
    except (FileNotFoundError, ValueError) as exc:
        st.error(str(exc))
        st.stop()

    st.sidebar.success(f"Loaded data source: {source_name}")
    filtered_df = render_sidebar_filters(base_df)

    if filtered_df.empty:
        st.warning("No records match the selected filters.")
        st.stop()

    render_metric_cards(filtered_df)
    render_overview_charts(filtered_df)
    render_player_trend_analysis(filtered_df)


if __name__ == "__main__":
    main()
