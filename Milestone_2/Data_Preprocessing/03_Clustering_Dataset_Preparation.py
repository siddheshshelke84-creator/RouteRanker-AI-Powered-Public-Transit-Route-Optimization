import pandas as pd
from pathlib import Path

project_path = Path(__file__).resolve().parent.parent
data_path = project_path / "Data" / "mumbai"
output_path = project_path / "Data Preprocessing" / "Outputs"

output_path.mkdir(parents=True, exist_ok=True)

route_profiles = pd.read_csv(data_path / "route_profiles.csv")
route_hourly = pd.read_csv(data_path / "route_hourly_activity.csv")

print("Route Profiles Shape:", route_profiles.shape)
print("Route Hourly Activity Shape:", route_hourly.shape)

hourly_features = route_hourly.groupby("route_id").agg(
    average_hourly_trips=("scheduled_trip_count", "mean"),
    active_hours=("clock_hour", "nunique")
).reset_index()

peak_hours = (
    route_hourly.loc[
        route_hourly.groupby("route_id")["scheduled_trip_count"].idxmax(),
        ["route_id", "clock_hour"]
    ]
    .rename(columns={"clock_hour": "peak_hour"})
)

hourly_features = hourly_features.merge(
    peak_hours,
    on="route_id",
    how="inner",
    validate="one_to_one"
)

clustering_data = pd.merge(
    route_profiles,
    hourly_features,
    on="route_id",
    how="inner"
)

features = [
    "total_trips",
    "unique_stops",
    "average_hourly_trips",
    "peak_hour",
    "active_hours"
]

print("\nClustering Dataset Shape:", clustering_data.shape)

print("\nClustering Dataset:")
print(clustering_data.head())

print("\nMissing Values:")
print(clustering_data.isnull().sum())

print("\nDuplicate Rows:", clustering_data.duplicated().sum())

if clustering_data[features].isnull().any().any():
    raise ValueError("Missing values found in clustering features.")

clustering_data.to_csv(
    output_path / "clustering_dataset.csv",
    index=False
)

print("\nClustering Features:")
print(features)

print("\nClustering Dataset Preparation Completed Successfully!")
print("Output Location:", output_path)