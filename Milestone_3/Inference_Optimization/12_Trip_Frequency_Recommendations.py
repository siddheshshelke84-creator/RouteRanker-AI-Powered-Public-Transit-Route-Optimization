
from pathlib import Path
import pandas as pd

project_folder = Path(r"D:\RouteRanker")

output_folder = (
    project_folder
    / "Model_Development"
    / "Inference_Optimization"
    / "Outputs"
)

candidate_file = output_folder / "inefficient_route_candidates.csv"
frequency_file = output_folder / "route_frequency_summary.csv"
headway_file = output_folder / "route_headway_summary.csv"
period_file = output_folder / "route_frequency_by_period.csv"

print("STEP 1: LOADING ANALYSIS DATA")

candidates = pd.read_csv(
    candidate_file,
    dtype={"route_id": str}
)

frequency = pd.read_csv(
    frequency_file,
    dtype={"route_id": str}
)

headway = pd.read_csv(
    headway_file,
    dtype={"route_id": str}
)

period_frequency = pd.read_csv(
    period_file,
    dtype={"route_id": str}
)

print("Candidate routes:", len(candidates))
print("Frequency records:", len(frequency))
print("Headway records:", len(headway))
print("Period records:", len(period_frequency))

print("\nSTEP 2: VALIDATING INPUT DATA")

required_headway_columns = {
    "route_id",
    "departure_intervals",
    "average_headway_minutes",
    "median_headway_minutes",
    "maximum_headway_minutes"
}

if not required_headway_columns.issubset(headway.columns):
    raise ValueError(
        "Required headway columns are missing."
    )

if candidates["route_id"].duplicated().any():
    raise ValueError("Duplicate route IDs in candidate data.")

if frequency["route_id"].duplicated().any():
    raise ValueError("Duplicate route IDs in frequency data.")

if headway["route_id"].duplicated().any():
    raise ValueError("Duplicate route IDs in headway data.")

print("Input validation: PASS")

print("\nSTEP 3: COMBINING ROUTE METRICS")

recommendations = candidates[
    ["route_id", "total_trips"]
].merge(
    frequency[
        [
            "route_id",
            "total_scheduled_trips",
            "active_departure_hours",
            "trips_per_active_hour"
        ]
    ],
    on="route_id",
    how="left",
    validate="one_to_one"
)

recommendations = recommendations.merge(
    headway[
        [
            "route_id",
            "departure_intervals",
            "average_headway_minutes",
            "median_headway_minutes",
            "minimum_headway_minutes",
            "maximum_headway_minutes"
        ]
    ],
    on="route_id",
    how="left",
    validate="one_to_one"
)

print("Routes combined:", len(recommendations))

print("\nSTEP 4: IDENTIFYING FREQUENCY REVIEW CONDITIONS")

recommendations["low_trip_count"] = (
    recommendations["total_scheduled_trips"] <= 5
)

recommendations["long_median_headway"] = (
    recommendations["median_headway_minutes"] >= 60
)

recommendations["large_departure_gap"] = (
    recommendations["maximum_headway_minutes"] >= 120
)

recommendations["limited_headway_evidence"] = (
    recommendations["departure_intervals"].fillna(0) < 3
)

recommendations["frequency_review_score"] = (
    recommendations["low_trip_count"].astype(int)
    + recommendations["long_median_headway"].astype(int)
    + recommendations["large_departure_gap"].astype(int)
)

print("Frequency review conditions calculated.")

print("\nSTEP 5: GENERATING RECOMMENDATIONS")

def generate_recommendation(row):

    if row["departure_intervals"] == 0:
        return "Insufficient departure interval data; inspect timetable"

    if row["limited_headway_evidence"]:
        return "Limited evidence; inspect individual scheduled departures"

    if row["frequency_review_score"] >= 2:
        return "Review timetable for possible additional departures"

    if row["frequency_review_score"] == 1:
        return "Monitor scheduled frequency and departure gaps"

    return "No immediate frequency adjustment indicated"

recommendations["frequency_recommendation"] = (
    recommendations.apply(
        generate_recommendation,
        axis=1
    )
)

recommendations["evidence_status"] = (
    recommendations["limited_headway_evidence"]
    .map({
        True: "Limited Evidence",
        False: "Multiple Intervals Available"
    })
)

print("\nSTEP 6: ANALYZING TIME PERIODS")

period_summary = (
    period_frequency
    .pivot_table(
        index="route_id",
        columns="time_period",
        values="scheduled_trips",
        aggfunc="sum",
        fill_value=0
    )
    .reset_index()
)

period_columns = [
    "Morning",
    "Afternoon",
    "Evening",
    "Night"
]

for column in period_columns:
    if column not in period_summary.columns:
        period_summary[column] = 0

period_summary = period_summary[
    ["route_id"] + period_columns
]

recommendations = recommendations.merge(
    period_summary,
    on="route_id",
    how="left",
    validate="one_to_one"
)

recommendations[period_columns] = (
    recommendations[period_columns].fillna(0).astype(int)
)

print("Time-period analysis completed.")

print("\nSTEP 7: CREATING FINAL RECOMMENDATION REPORT")

recommendations = recommendations.sort_values(
    ["frequency_review_score", "total_scheduled_trips"],
    ascending=[False, True]
)

recommendations.to_csv(
    output_folder / "trip_frequency_recommendations.csv",
    index=False
)

review_routes = recommendations[
    recommendations["frequency_review_score"] >= 1
].copy()

review_routes.to_csv(
    output_folder / "routes_requiring_frequency_review.csv",
    index=False
)

print("Total routes analyzed:", len(recommendations))
print("Routes requiring review:", len(review_routes))

print("\nRECOMMENDATION DISTRIBUTION")

print(
    recommendations["frequency_recommendation"]
    .value_counts()
    .to_string()
)

print("\nTOP 10 ROUTES FOR FREQUENCY REVIEW")

display_columns = [
    "route_id",
    "total_scheduled_trips",
    "median_headway_minutes",
    "maximum_headway_minutes",
    "frequency_review_score",
    "frequency_recommendation"
]

print(
    recommendations[display_columns]
    .head(10)
    .to_string(index=False)
)

print("\nSTEP 8: SAVING OUTPUT FILES")

print(output_folder / "trip_frequency_recommendations.csv")
print(output_folder / "routes_requiring_frequency_review.csv")

print("\nTRIP FREQUENCY RECOMMENDATIONS: PASS")
