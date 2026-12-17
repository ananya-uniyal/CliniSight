"""Streamlit dashboard for the CliniSight clinical study sample."""

from textwrap import wrap

import pandas as pd
import plotly.express as px
import streamlit as st

import db


BLUE = "#1C609D"
TEAL = "#137D80"
INK = "#183048"
PHASE_COLORS = {"Missing phase": "#38556E", "Not Applicable": "#8193A5"}
CACHE_SECONDS = 300


@st.cache_data(ttl=CACHE_SECONDS, show_spinner=False)
def overview_data():
    return db.get_overview_stats(), db.get_phase_distribution(), db.get_status_distribution()


@st.cache_data(ttl=CACHE_SECONDS, show_spinner=False)
def filter_options():
    return db.get_filter_options()


@st.cache_data(ttl=CACHE_SECONDS, max_entries=48, show_spinner=False)
def explorer_data(search, phase, status, sponsor):
    return db.search_trials(search, phase=phase, status=status, sponsor=sponsor)


@st.cache_data(ttl=CACHE_SECONDS, show_spinner=False)
def analytics_data():
    return (
        db.get_top_conditions(), db.get_top_sponsors(), db.get_studies_by_start_year(),
        db.get_enrollment_by_phase(),
    )


def show_chart(figure, key, *, left_margin=8):
    figure.update_layout(
        template="plotly_white", font=dict(family="Source Sans 3, Source Sans Pro, sans-serif", color=INK),
        margin=dict(l=left_margin, r=16, t=14, b=8), showlegend=False,
    )
    st.plotly_chart(figure, key=key, theme=None, width="stretch", config={"displaylogo": False})


def study_count_chart(data, category, color, key):
    if data.empty:
        st.info("No study counts are available.")
        return

    wrapped_labels = [wrap(label, width=25) for label in data[category]]
    labels = ["<br>".join(parts) for parts in wrapped_labels]
    # Reserve space for category labels before Plotly measures the web font.
    left_margin = 26 + 7 * max(len(part) for parts in wrapped_labels for part in parts)
    figure = px.bar(
        data.assign(label=labels), x="study_count", y="label", orientation="h",
        custom_data=[category], color_discrete_sequence=[color], height=380, text_auto=",d",
    )
    figure.update_traces(
        textposition="outside", cliponaxis=False, hovertemplate="%{customdata[0]}<br>%{x:,} studies<extra></extra>",
    )
    if category == "phase":
        figure.update_traces(marker_color=[PHASE_COLORS.get(phase, color) for phase in data[category]])
    figure.update_yaxes(title=None, autorange="reversed", automargin=True, ticklabelstandoff=6)
    figure.update_xaxes(title="Studies", tickformat=",d", range=[0, data["study_count"].max() * 1.20])
    show_chart(figure, key, left_margin=left_margin)


def show_overview():
    st.title("Overview")
    totals, phases, statuses = overview_data()
    if totals.empty or not totals.iloc[0]["total_studies"]:
        st.info("No studies are available. Load the CliniSight dataset to view this page.")
        return

    stats = totals.iloc[0]
    st.caption(
        f"{stats['total_studies']:,} sampled study records from ClinicalTrials.gov. "
        "Recruitment status reflects the downloaded snapshot. Recorded enrollment includes actual and estimated values."
    )
    metrics = {
        "Total Studies": "total_studies", "Completed Studies": "completed_studies",
        "Recruiting Studies": "recruiting_studies", "Total Recorded Enrollment": "total_recorded_enrollment",
    }
    metric_grid = st.grid(4, min_column_width=165, gap="small")
    for label, key in metrics.items():
        value = stats[key]
        metric_grid.metric(label, f"{value:,.0f}" if pd.notna(value) else "Unavailable")

    chart_grid = st.grid(2, min_column_width=365, gap="medium")
    with chart_grid.cell():
        st.markdown("#### Study Distribution by Phase")
        study_count_chart(phases, "phase", BLUE, "overview_phases")
    with chart_grid.cell():
        st.markdown("#### Study Distribution by Recruitment Status")
        study_count_chart(statuses, "status", TEAL, "overview_statuses")


def reset_filters():
    st.session_state.update(trial_search="", trial_phase=None, trial_status=None, trial_sponsor=None)


def show_explorer():
    st.title("Clinical Trial Explorer")
    options = filter_options()
    search = st.text_input("Search by study title or medical condition", placeholder="e.g. asthma", key="trial_search")
    phase_column, status_column, sponsor_column, reset_column = st.columns([1, 1, 1.45, 0.85], vertical_alignment="bottom")
    phase = phase_column.selectbox("Phase", [None, *options["phase"]], format_func=lambda value: value or "All", key="trial_phase")
    status = status_column.selectbox(
        "Recruitment status", [None, *options["status"]], format_func=lambda value: value or "All", key="trial_status",
    )
    sponsor = sponsor_column.selectbox(
        "Lead sponsor", [None, *options["sponsor"]], format_func=lambda value: value or "All", key="trial_sponsor",
    )
    reset_column.button("Reset Filters", on_click=reset_filters, width="stretch", wrap=True)

    results = explorer_data(search.strip() or None, phase, status, sponsor)
    count_column, export_column = st.columns([3, 1], vertical_alignment="center")
    noun = "study" if len(results) == 1 else "studies"
    count_column.subheader(f"{len(results):,} matching {noun}")
    if results.empty:
        st.info("No studies match these filters. Try a different search or reset the filters.")
        return

    export_column.download_button(
        "Download CSV", results.to_csv(index=False).encode("utf-8"), file_name="clinisight_trials.csv",
        mime="text/csv", on_click="ignore", icon=":material/download:", width="stretch",
    )
    table = results.assign(trial_id="https://clinicaltrials.gov/study/" + results["trial_id"])
    st.dataframe(
        table, hide_index=True, width="stretch",
        column_config={
            "trial_id": st.column_config.LinkColumn("NCT ID", display_text=r"(NCT[0-9]{8})", width=120, pinned=True),
            "title": st.column_config.TextColumn("Study title", width=345),
            "conditions": st.column_config.TextColumn("Medical conditions", width=285),
            "phase": "Phase",
            "status": "Recruitment status",
            "study_type": "Study type",
            "sponsor_name": st.column_config.TextColumn("Lead sponsor", width=240),
            "enrollment": st.column_config.NumberColumn("Enrollment", format="localized"),
            "start_date": "Start date",
            "completion_date": "Completion date",
        },
    )


def show_analytics():
    st.title("Analytics")
    conditions, sponsors, years, enrollment = analytics_data()
    chart_grid = st.grid(2, min_column_width=365, gap="medium")
    with chart_grid.cell():
        st.markdown("#### Top 10 Medical Conditions")
        study_count_chart(conditions, "condition_name", TEAL, "top_conditions")
    with chart_grid.cell():
        st.markdown("#### Top 10 Lead Sponsors")
        study_count_chart(sponsors, "sponsor_name", BLUE, "top_sponsors")

    st.subheader("Studies by Reported Start Year")
    st.caption("Counts describe reported starts in this sample. Reported dates may be estimated, including future years.")
    if years.empty:
        st.info("No reported start years are available.")
    else:
        trend = px.line(
            years, x="start_year", y="study_count", markers=True, height=320, color_discrete_sequence=[BLUE],
            labels={"start_year": "Reported start year", "study_count": "Studies"},
        )
        trend.update_traces(hovertemplate="%{x}<br>%{y:,} studies<extra></extra>")
        trend.update_xaxes(tickformat="d", dtick=5)
        trend.update_yaxes(rangemode="tozero", tickformat=",d")
        show_chart(trend, "start_years")

    st.subheader("Recorded Enrollment by Phase")
    st.caption("Totals include actual and estimated enrollment. Averages use studies with a recorded value, including zero.")
    known = enrollment.dropna(subset=["total_recorded_enrollment"])
    if known.empty:
        st.info("No recorded enrollment is available.")
    else:
        comparison = px.bar(
            known, x="total_recorded_enrollment", y="phase", orientation="h", height=355, text_auto=",.0f",
            custom_data=["average_recorded_enrollment", "studies_with_known_enrollment"],
            labels={"phase": "Phase", "total_recorded_enrollment": "Recorded enrollment"},
        )
        comparison.update_traces(
            marker_color=[PHASE_COLORS.get(phase, TEAL) for phase in known["phase"]],
            textposition="outside", cliponaxis=False,
            hovertemplate=(
                "%{y}<br>Total recorded enrollment %{x:,.0f}<br>"
                "Average recorded enrollment %{customdata[0]:,.2f}<br>"
                "%{customdata[1]:,} studies with known enrollment<extra></extra>"
            ),
        )
        comparison.update_yaxes(title=None, autorange="reversed", automargin=True, ticklabelstandoff=8)
        comparison.update_xaxes(tickformat="~s", range=[0, max(1, known["total_recorded_enrollment"].max() * 1.30)])
        comparison.update_layout(hovermode="y")
        show_chart(comparison, "enrollment_by_phase", left_margin=140)


def main():
    st.set_page_config(page_title="CliniSight", layout="wide", initial_sidebar_state="auto")
    st.sidebar.title("CliniSight")
    st.sidebar.caption("Clinical trial analytics")
    st.sidebar.divider()
    pages = {"Overview": show_overview, "Clinical Trial Explorer": show_explorer, "Analytics": show_analytics}
    page = st.sidebar.radio("Dashboard pages", tuple(pages), label_visibility="collapsed")
    try:
        pages[page]()
    except (RuntimeError, OSError):
        st.error("CliniSight could not load the study data. Check that MySQL is running and the local database settings are correct.")


if __name__ == "__main__":
    main()
