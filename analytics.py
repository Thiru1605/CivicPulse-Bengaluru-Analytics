import pandas as pd
import numpy as np


# Complaint Priority Index
def calculate_priority(df, reference_date):

    data = df.copy()

    data["created_at"] = pd.to_datetime(data["created_at"])

    pending = data[
        data["complaint_status_title"].isin(
            ["Open", "Re-opened"]
        )
    ].copy()

    pending["backlog_days"] = (
        reference_date - pending["created_at"]
    ).dt.days.clip(lower=0)

    pending["age_score"] = (
        pending["backlog_days"] / 365 * 100
    ).clip(upper=100)

    pending["engagement_score"] = (
        pending["comment_count"] / 10 * 100
    ).clip(upper=100)

    frequency = pending["category_title"].value_counts()

    pending["frequency_score"] = (
        pending["category_title"].map(frequency)
        / max(frequency.max(), 1)
        * 100
    )

    pending["priority_score"] = (
        0.50 * pending["age_score"]
        + 0.30 * pending["engagement_score"]
        + 0.20 * pending["frequency_score"]
    ).round(2)

    pending["priority_level"] = pd.cut(
        pending["priority_score"],
        bins=[-1, 25, 50, 75, 100],
        labels=["Low", "Medium", "High", "Critical"]
    )

    return pending.sort_values(
        "priority_score",
        ascending=False
    )


# Ward Performance Ranking
def ward_performance(df):

    data = df.copy()

    data["resolved_flag"] = (
        data["complaint_status_title"] == "Resolved"
    ).astype(int)

    data["pending_flag"] = (
        data["complaint_status_title"].isin(
            ["Open", "Re-opened"]
        )
    ).astype(int)

    ward = data.groupby("ward_title").agg(
        total_complaints=("complaint_id", "count"),
        resolved_complaints=("resolved_flag", "sum"),
        pending_complaints=("pending_flag", "sum")
    ).reset_index()

    ward["resolution_rate"] = (
        ward["resolved_complaints"]
        / ward["total_complaints"] * 100
    ).round(2)

    ward["backlog_rate"] = (
        ward["pending_complaints"]
        / ward["total_complaints"] * 100
    ).round(2)

    # Exclude wards with very few complaints
    ward = ward[ward["total_complaints"] >= 10].copy()

    ward = ward.sort_values(
        "resolution_rate",
        ascending=False
    ).reset_index(drop=True)

    ward["rank"] = ward.index + 1

    return ward


# Backlog Age Analysis
def backlog_analysis(priority_df):

    data = priority_df.copy()

    data["age_group"] = pd.cut(
        data["backlog_days"],
        bins=[-1, 30, 90, 180, 365, np.inf],
        labels=[
            "0-30 Days",
            "31-90 Days",
            "91-180 Days",
            "181-365 Days",
            "Above 365 Days"
        ]
    )

    return (
        data.groupby("age_group", observed=False)
        .size()
        .reset_index(name="complaints")
    )


# Automated Analytical Insights
def generate_insights(df):

    if df.empty:
        return ["No complaints available."]

    total = len(df)

    resolved = (
        df["complaint_status_title"] == "Resolved"
    ).sum()

    rate = resolved / total * 100

    insights = [
        f"Total complaints analyzed: {total:,}.",
        f"Overall resolution rate: {rate:.2f}%."
    ]

    categories = df["category_title"].value_counts()
    wards = df["ward_title"].value_counts()
    agencies = df["civic_agency_title"].value_counts()

    if not categories.empty:
        insights.append(
            f"Most reported category: "
            f"{categories.index[0]} "
            f"({categories.iloc[0]:,} complaints)."
        )

    if not wards.empty:
        insights.append(
            f"Ward with highest complaint volume: "
            f"{wards.index[0]} "
            f"({wards.iloc[0]:,} complaints)."
        )

    if not agencies.empty:
        insights.append(
            f"Agency with highest complaint volume: "
            f"{agencies.index[0]}."
        )

    return insights