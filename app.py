from analytics import (
    calculate_priority,
    ward_performance,
    backlog_analysis,
    generate_insights
)
import streamlit as st
import pandas as pd
import plotly.express as px
from database import load_complaints

# Page configuration
st.set_page_config(
    page_title="CivicPulse - Bengaluru",
    page_icon="🏙️",
    layout="wide"
)

# Load dataset
@st.cache_data(ttl=300)
def load_data():
    return load_complaints()

df = load_data()

# Sidebar
st.sidebar.title("CivicPulse")

page = st.sidebar.radio(
    "Navigation",
    [
        "Executive Overview",
        "Ward & Backlog Analysis",
        "Category & Agency Analysis",
        "Complaint Priority Intelligence",
        "Ward Performance Ranking",
        "Automated Insights",
        "Complaint Heatmap",
        "Complaint Forecasting"
    ]
)

st.sidebar.header("Filters")

years = st.sidebar.multiselect(
    "Select Year",
    sorted(df["complaint_year"].unique())
)

wards = st.sidebar.multiselect(
    "Select Ward",
    sorted(df["ward_title"].dropna().unique())
)

categories = st.sidebar.multiselect(
    "Select Category",
    sorted(df["category_title"].dropna().unique())
)

statuses = st.sidebar.multiselect(
    "Complaint Status",
    sorted(df["complaint_status_title"].dropna().unique())
)

# Apply filters
filtered = df.copy()

if years:
    filtered = filtered[
        filtered["complaint_year"].isin(years)
    ]

if wards:
    filtered = filtered[
        filtered["ward_title"].isin(wards)
    ]

if categories:
    filtered = filtered[
        filtered["category_title"].isin(categories)
    ]

if statuses:
    filtered = filtered[
        filtered["complaint_status_title"].isin(statuses)
    ]

# Header
st.title("🏙️ CivicPulse")
st.caption("Bengaluru Civic Complaint Intelligence & Analytics")

if filtered.empty:
    st.warning("No complaints match the selected filters.")
    st.stop()

# KPI calculations
total = len(filtered)

resolved = (
    filtered["complaint_status_title"] == "Resolved"
).sum()

backlog = filtered["complaint_status_title"].isin(
    ["Open", "Re-opened"]
).sum()

resolution_rate = (resolved / total * 100) if total else 0

# PAGE 1
if page == "Executive Overview":

    st.header("Executive Overview")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Complaints", f"{total:,}")
    c2.metric("Resolved Complaints", f"{resolved:,}")
    c3.metric("Open Backlog", f"{backlog:,}")
    c4.metric("Resolution Rate", f"{resolution_rate:.2f}%")

    st.divider()

    monthly = (
        filtered.groupby("complaint_year_month")
        .size()
        .reset_index(name="Complaints")
        .sort_values("complaint_year_month")
    )

    fig = px.line(
        monthly,
        x="complaint_year_month",
        y="Complaints",
        markers=True,
        title="Monthly Complaint Trends"
    )

    st.plotly_chart(fig, use_container_width=True)

    col1, col2 = st.columns(2)

    with col1:

        status_counts = (
            filtered["complaint_status_title"]
            .value_counts()
            .reset_index()
        )

        status_counts.columns = ["Status", "Count"]

        fig = px.pie(
            status_counts,
            names="Status",
            values="Count",
            hole=0.45,
            title="Complaint Status Distribution"
        )

        st.plotly_chart(fig, use_container_width=True)

    with col2:

        top_categories = (
            filtered["category_title"]
            .value_counts()
            .head(10)
            .reset_index()
        )

        top_categories.columns = ["Category", "Count"]

        fig = px.bar(
            top_categories,
            x="Count",
            y="Category",
            orientation="h",
            title="Top 10 Complaint Categories"
        )

        fig.update_layout(
            yaxis={"categoryorder": "total ascending"}
        )

        st.plotly_chart(fig, use_container_width=True)


# PAGE 2
elif page == "Ward & Backlog Analysis":

    st.header("Ward & Backlog Analysis")

    ward_data = (
        filtered.groupby("ward_title")
        .size()
        .reset_index(name="Complaints")
        .sort_values("Complaints", ascending=False)
        .head(15)
    )

    fig = px.bar(
        ward_data,
        x="Complaints",
        y="ward_title",
        orientation="h",
        color="Complaints",
        title="Top 15 Wards by Complaint Volume"
    )

    fig.update_layout(
        yaxis={"categoryorder": "total ascending"}
    )

    st.plotly_chart(fig, use_container_width=True)

    pending = filtered[
        filtered["complaint_status_title"].isin(
            ["Open", "Re-opened"]
        )
    ]

    backlog_data = (
        pending.groupby("ward_title")
        .size()
        .reset_index(name="Backlog")
        .sort_values("Backlog", ascending=False)
        .head(15)
    )

    fig = px.bar(
        backlog_data,
        x="Backlog",
        y="ward_title",
        orientation="h",
        color="Backlog",
        color_continuous_scale="Reds",
        title="Wards with Highest Open Backlog"
    )

    fig.update_layout(
        yaxis={"categoryorder": "total ascending"}
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Complaint Location Map")

    map_data = filtered[
        ["latitude", "longitude"]
    ].dropna().copy()

    # Restrict map to approximate Bengaluru region
    map_data = map_data[
        map_data["latitude"].between(12.7, 13.3)
        & map_data["longitude"].between(77.3, 77.9)
    ]

    # Round coordinates to reduce location precision
    map_data = map_data.round(3)

    if not map_data.empty:
        st.map(map_data)
    else:
        st.info("No valid map coordinates available.")


# PAGE 3
elif page == "Category & Agency Analysis":

    st.header("Category & Agency Analysis")

    agency = (
        filtered.assign(
            resolved_flag=(
                filtered["complaint_status_title"] == "Resolved"
            ).astype(int)
        )
        .groupby("civic_agency_title")
        .agg(
            Total=("complaint_id", "count"),
            Resolved=("resolved_flag", "sum")
        )
        .reset_index()
    )

    agency["Resolution Rate"] = (
        agency["Resolved"] / agency["Total"] * 100
    ).round(2)

    fig = px.bar(
        agency,
        x="civic_agency_title",
        y="Resolution Rate",
        color="Resolution Rate",
        hover_data=["Total", "Resolved"],
        title="Civic Agency Resolution Performance"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Agency Performance Table")

    st.dataframe(
        agency,
        use_container_width=True,
        hide_index=True
    )

    engagement = (
        filtered.groupby("category_title")["comment_count"]
        .sum()
        .reset_index()
        .sort_values("comment_count", ascending=False)
        .head(10)
    )

    fig = px.bar(
        engagement,
        x="comment_count",
        y="category_title",
        orientation="h",
        title="Citizen Engagement by Category"
    )

    fig.update_layout(
        yaxis={"categoryorder": "total ascending"}
    )

    st.plotly_chart(fig, use_container_width=True)

elif page == "Complaint Priority Intelligence":

    st.header("Complaint Priority Intelligence")

    reference_date = df["created_at"].max()

    st.caption(
        f"Historical reference date: "
        f"{reference_date.date()}"
    )

    priority = calculate_priority(
        filtered,
        reference_date
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Critical",
        int((priority["priority_level"] == "Critical").sum())
    )

    c2.metric(
        "High",
        int((priority["priority_level"] == "High").sum())
    )

    c3.metric(
        "Medium",
        int((priority["priority_level"] == "Medium").sum())
    )

    c4.metric(
        "Low",
        int((priority["priority_level"] == "Low").sum())
    )

    counts = (
        priority["priority_level"]
        .value_counts()
        .reset_index()
    )

    counts.columns = ["Priority", "Complaints"]

    fig = px.bar(
        counts,
        x="Priority",
        y="Complaints",
        color="Priority",
        color_discrete_map={
            "Critical": "#dc2626",
            "High": "#ea580c",
            "Medium": "#eab308",
            "Low": "#16a34a"
        },
        title="Complaint Priority Distribution"
    )

    st.plotly_chart(fig)

    st.subheader("Top 50 Priority Complaints")

    columns = [
        "complaint_id",
        "category_title",
        "ward_title",
        "backlog_days",
        "comment_count",
        "priority_score",
        "priority_level"
    ]

    st.dataframe(
        priority[columns].head(50),
        hide_index=True
    )

    st.download_button(
        "Download Priority Report",
        priority[columns].to_csv(index=False),
        file_name="complaint_priority_report.csv",
        mime="text/csv"
    )

    age_data = backlog_analysis(priority)

    fig = px.bar(
        age_data,
        x="age_group",
        y="complaints",
        color="complaints",
        title="Backlog Age Distribution"
    )

    st.plotly_chart(fig)

elif page == "Ward Performance Ranking":

    st.header("Ward Performance Ranking")

    ranking = ward_performance(filtered)

    if ranking.empty:

        st.info("No wards meet the minimum complaint count.")

    else:

        c1, c2 = st.columns(2)

        c1.metric(
            "Highest Resolution Rate",
            f"{ranking.iloc[0]['resolution_rate']:.2f}%"
        )

        c2.metric(
            "Top Performing Ward",
            ranking.iloc[0]["ward_title"]
        )

        fig = px.bar(
            ranking.head(10),
            x="resolution_rate",
            y="ward_title",
            orientation="h",
            color="resolution_rate",
            color_continuous_scale="Greens",
            title="Top 10 Wards by Resolution Rate"
        )

        fig.update_layout(
            yaxis={"categoryorder": "total ascending"}
        )

        st.plotly_chart(fig)

        fig = px.bar(
            ranking.tail(10),
            x="resolution_rate",
            y="ward_title",
            orientation="h",
            color="resolution_rate",
            color_continuous_scale="Reds",
            title="10 Wards with Lowest Resolution Rates"
        )

        st.plotly_chart(fig)

        st.subheader("Complete Ward Ranking")

        st.dataframe(ranking, hide_index=True)

        st.download_button(
            "Download Ward Performance Report",
            ranking.to_csv(index=False),
            file_name="ward_performance.csv",
            mime="text/csv"
        )

elif page == "Automated Insights":

    st.header("Automated Analytical Insights")

    insights = generate_insights(filtered)

    for index, insight in enumerate(insights, start=1):

        st.info(f"Insight {index}: {insight}")

    st.download_button(
        "Download Insights",
        "\n".join(insights),
        file_name="analytical_insights.txt",
        mime="text/plain"
    )

elif page == "Complaint Heatmap":

    st.header("Geographical Complaint Heatmap")

    geo = filtered.dropna(
        subset=["latitude", "longitude"]
    ).copy()

    geo = geo[
        geo["latitude"].between(12.7, 13.3)
        & geo["longitude"].between(77.3, 77.9)
    ]

    geo["latitude"] = geo["latitude"].round(3)
    geo["longitude"] = geo["longitude"].round(3)

    fig = px.density_map(
        geo,
        lat="latitude",
        lon="longitude",
        radius=20,
        center={"lat": 12.9716, "lon": 77.5946},
        zoom=10,
        map_style="open-street-map",
        height=650
    )

    st.plotly_chart(fig)


elif page == "Complaint Forecasting":

    st.header("Complaint Volume Forecasting")

    monthly = (
        filtered.set_index("created_at")
        .resample("MS")
        .size()
    )

    if len(monthly) >= 3:

        forecast = monthly.tail(3).mean()

        future_dates = pd.date_range(
            monthly.index[-1] + pd.offsets.MonthBegin(1),
            periods=3,
            freq="MS"
        )

        historical = pd.DataFrame({
            "Date": monthly.index,
            "Complaints": monthly.values,
            "Type": "Historical"
        })

        predicted = pd.DataFrame({
            "Date": future_dates,
            "Complaints": [round(forecast)] * 3,
            "Type": "Forecast"
        })

        result = pd.concat(
            [historical, predicted],
            ignore_index=True
        )

        st.metric(
            "Expected Monthly Complaints",
            round(forecast)
        )

        fig = px.line(
            result,
            x="Date",
            y="Complaints",
            color="Type",
            markers=True,
            title="Next 3 Months Complaint Forecast"
        )

        st.plotly_chart(fig)

        st.dataframe(predicted, hide_index=True)

        st.caption(
            "Forecast method: 3-month moving average baseline."
        )

    else:
        st.warning("Insufficient historical data.")


# Footer
st.divider()
st.caption("CivicPulse | Bengaluru Civic Complaints Analytics")