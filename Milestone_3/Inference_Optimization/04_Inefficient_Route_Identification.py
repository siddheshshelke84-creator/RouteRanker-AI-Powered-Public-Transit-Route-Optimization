
from pathlib import Path
import pandas as pd
import numpy as np

project_folder = Path(r"D:\RouteRanker")

data_folder = project_folder / "Data Preprocessing" / "Outputs"

output_folder = (
    project_folder
    / "Model_Development"
    / "Inference_Optimization"
    / "Outputs"
)

output_folder.mkdir(parents=True, exist_ok=True)

kmeans_data = pd.read_csv(
    output_folder / "kmeans_inference_results.csv"
)

dbscan_data = pd.read_csv(
    output_folder / "dbscan_inference_results.csv"
)

classification_data = pd.read_csv(
    output_folder / "classification_matching_results.csv"
)

clustering_train = pd.read_csv(
    data_folder / "clustering_train.csv"
)

print("ALL DATASETS LOADED SUCCESSFULLY")

print("K-Means:", kmeans_data.shape)
print("DBSCAN:", dbscan_data.shape)
print("Classification:", classification_data.shape)
print("Clustering Training:", clustering_train.shape)

if kmeans_data["route_id"].duplicated().any():
    raise ValueError("Duplicate K-Means route IDs found.")

if dbscan_data["route_id"].duplicated().any():
    raise ValueError("Duplicate DBSCAN route IDs found.")

if classification_data["route_id"].duplicated().any():
    raise ValueError("Duplicate classification route IDs found.")

route_data = kmeans_data.merge(
    dbscan_data[
        ["route_id", "dbscan_cluster", "assignment_status"]
    ],
    on="route_id",
    how="inner",
    validate="one_to_one"
)

route_data = route_data.merge(
    classification_data[
        [
            "route_id",
            "rf_predicted_activity",
            "rf_confidence",
            "xgb_predicted_activity",
            "xgb_confidence",
            "classification_training_overlap"
        ]
    ],
    on="route_id",
    how="left",
    validate="one_to_one"
)

if len(route_data) != len(kmeans_data):
    raise ValueError("Route matching failed.")

if route_data[
    ["rf_predicted_activity", "xgb_predicted_activity"]
].isna().any().any():
    raise ValueError("Missing classification predictions found.")

print("\nROUTE DATASETS MERGED SUCCESSFULLY")
print("Total validation routes:", len(route_data))

matched_routes = int(
    route_data["classification_training_overlap"].sum()
)

print("\nCLASSIFICATION OVERLAP AUDIT")
print("Routes overlapping classifier training:", matched_routes)
print("Routes outside classifier training:", len(route_data) - matched_routes)

metrics = [
    "total_trips",
    "average_hourly_trips",
    "active_hours"
]

thresholds = {}

for metric in metrics:
    thresholds[metric] = clustering_train[metric].quantile(0.25)

print("\nTRAINING DATA LOW ACTIVITY THRESHOLDS")

for metric, threshold in thresholds.items():
    print(f"{metric}: {threshold:.4f}")

route_data["low_total_trips"] = (
    route_data["total_trips"] <= thresholds["total_trips"]
)

route_data["low_hourly_activity"] = (
    route_data["average_hourly_trips"]
    <= thresholds["average_hourly_trips"]
)

route_data["low_active_hours"] = (
    route_data["active_hours"] <= thresholds["active_hours"]
)

route_data["low_activity_indicator_count"] = (
    route_data[
        [
            "low_total_trips",
            "low_hourly_activity",
            "low_active_hours"
        ]
    ].sum(axis=1)
)

route_data["dbscan_noise"] = (
    route_data["dbscan_cluster"] == -1
)

route_data["potentially_inefficient"] = (
    route_data["low_activity_indicator_count"] >= 2
)

def identify_reason(row):
    reasons = []

    if row["low_total_trips"]:
        reasons.append("Low total scheduled trips")

    if row["low_hourly_activity"]:
        reasons.append("Low average hourly activity")

    if row["low_active_hours"]:
        reasons.append("Low active service hours")

    if row["dbscan_noise"]:
        reasons.append("Unusual DBSCAN pattern")

    if not reasons:
        return "No major warning indicators"

    return "; ".join(reasons)

route_data["identification_reason"] = route_data.apply(
    identify_reason,
    axis=1
)

route_data["route_status"] = np.where(
    route_data["potentially_inefficient"],
    "Potentially Inefficient",
    "Regular Review"
)

all_results_file = (
    output_folder / "route_efficiency_analysis.csv"
)

route_data.to_csv(all_results_file, index=False)

candidate_routes = route_data[
    route_data["potentially_inefficient"]
].copy()

candidate_routes = candidate_routes.sort_values(
    by="low_activity_indicator_count",
    ascending=False
)

candidate_file = (
    output_folder / "inefficient_route_candidates.csv"
)

candidate_routes.to_csv(candidate_file, index=False)

print("\nROUTE IDENTIFICATION SUMMARY")

print("Total routes analyzed:", len(route_data))
print("Potentially inefficient routes:", len(candidate_routes))
print(
    "Routes requiring regular review:",
    len(route_data) - len(candidate_routes)
)

print("DBSCAN noise routes:", int(route_data["dbscan_noise"].sum()))

print("\nROUTE STATUS DISTRIBUTION")
print(route_data["route_status"].value_counts())

print("\nTOP 10 POTENTIALLY INEFFICIENT ROUTES")

display_columns = [
    "route_id",
    "total_trips",
    "average_hourly_trips",
    "active_hours",
    "kmeans_cluster",
    "dbscan_cluster",
    "rf_predicted_activity",
    "xgb_predicted_activity",
    "classification_training_overlap",
    "low_activity_indicator_count",
    "identification_reason"
]

if candidate_routes.empty:
    print("No routes met the candidate criteria.")
else:
    print(
        candidate_routes[display_columns]
        .head(10)
        .to_string(index=False)
    )

print("\nSAVED FILES:")
print(all_results_file)
print(candidate_file)

print("\nINEFFICIENT ROUTE IDENTIFICATION: PASS")
