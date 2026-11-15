
from pathlib import Path
import pandas as pd

project_folder = Path(r"D:\RouteRanker")

output_folder = (
    project_folder
    / "Model_Development"
    / "Inference_Optimization"
    / "Outputs"
)

recommendation_file = (
    output_folder / "trip_frequency_recommendations.csv"
)

print("STEP 1: LOADING OPTIMIZATION RECOMMENDATIONS")

recommendations = pd.read_csv(
    recommendation_file,
    dtype={"route_id": str}
)

print("Routes loaded:", len(recommendations))

print("\nSTEP 2: VALIDATING INPUT DATA")

required_columns = {
    "route_id",
    "total_scheduled_trips",
    "frequency_recommendation"
}

if not required_columns.issubset(recommendations.columns):
    raise ValueError(
        f"Missing columns: "
        f"{required_columns - set(recommendations.columns)}"
    )

if recommendations["route_id"].duplicated().any():
    raise ValueError("Duplicate route IDs detected.")

if recommendations["total_scheduled_trips"].isna().any():
    raise ValueError("Missing scheduled trip counts detected.")

if (recommendations["total_scheduled_trips"] < 0).any():
    raise ValueError("Negative scheduled trip counts detected.")

print("Input validation: PASS")

print("\nSTEP 3: CALCULATING CURRENT METRICS")

impact = recommendations[
    [
        "route_id",
        "total_scheduled_trips",
        "frequency_recommendation"
    ]
].copy()

impact = impact.rename(
    columns={
        "total_scheduled_trips": "current_scheduled_trips"
    }
)

impact["current_scheduled_trips"] = (
    impact["current_scheduled_trips"].astype(int)
)

print(
    "Current total scheduled trips:",
    impact["current_scheduled_trips"].sum()
)

print("\nSTEP 4: CREATING HYPOTHETICAL SCENARIO")

target_recommendation = (
    "Review timetable for possible additional departures"
)

impact["hypothetical_additional_trips"] = (
    impact["frequency_recommendation"]
    .eq(target_recommendation)
    .astype(int)
)

impact["proposed_scheduled_trips"] = (
    impact["current_scheduled_trips"]
    + impact["hypothetical_additional_trips"]
)

print(
    "Routes receiving hypothetical additional trips:",
    int(impact["hypothetical_additional_trips"].sum())
)

print(
    "Hypothetical additional trips:",
    int(impact["hypothetical_additional_trips"].sum())
)

print("\nSTEP 5: CALCULATING ROUTE-LEVEL IMPACT")

impact["trip_count_change"] = (
    impact["proposed_scheduled_trips"]
    - impact["current_scheduled_trips"]
)

impact["trip_change_percentage"] = (
    impact["trip_count_change"]
    .div(impact["current_scheduled_trips"].replace(0, pd.NA))
    .mul(100)
    .fillna(0)
    .round(2)
)

impact["scenario_status"] = (
    impact["hypothetical_additional_trips"]
    .map({
        1: "Hypothetical Additional Trip",
        0: "No Scenario Change"
    })
)

print("\nSTEP 6: CALCULATING OVERALL IMPACT")

current_total = int(
    impact["current_scheduled_trips"].sum()
)

proposed_total = int(
    impact["proposed_scheduled_trips"].sum()
)

additional_total = proposed_total - current_total

overall_change = (
    additional_total / current_total * 100
    if current_total > 0 else 0
)

summary = pd.DataFrame([
    {
        "metric": "Routes analyzed",
        "current_value": len(impact),
        "proposed_value": len(impact)
    },
    {
        "metric": "Total scheduled trips",
        "current_value": current_total,
        "proposed_value": proposed_total
    },
    {
        "metric": "Additional scheduled trips",
        "current_value": 0,
        "proposed_value": additional_total
    },
    {
        "metric": "Routes receiving additional trips",
        "current_value": 0,
        "proposed_value": int(
            impact["hypothetical_additional_trips"].sum()
        )
    }
])

print("Current scheduled trips:", current_total)
print("Proposed scheduled trips:", proposed_total)
print("Additional scheduled trips:", additional_total)
print("Overall trip increase: {:.2f}%".format(overall_change))

print("\nSTEP 7: SAVING IMPACT RESULTS")

impact.to_csv(
    output_folder / "route_optimization_impact.csv",
    index=False
)

summary.to_csv(
    output_folder / "optimization_impact_summary.csv",
    index=False
)

print("\nSTEP 8: DISPLAYING TOP SCENARIO ROUTES")

scenario_routes = impact[
    impact["hypothetical_additional_trips"] > 0
]

print(
    scenario_routes[
        [
            "route_id",
            "current_scheduled_trips",
            "proposed_scheduled_trips",
            "trip_count_change",
            "trip_change_percentage"
        ]
    ].to_string(index=False)
)

print("\nOVERALL IMPACT SUMMARY")

print(summary.to_string(index=False))

print("\nSAVED FILES:")
print(output_folder / "route_optimization_impact.csv")
print(output_folder / "optimization_impact_summary.csv")

print("\nOPTIMIZATION IMPACT ANALYSIS: PASS")
