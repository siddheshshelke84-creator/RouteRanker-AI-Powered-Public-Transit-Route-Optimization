from pathlib import Path
import pandas as pd

folder = Path("Data") / "mumbai"

print("\n========== MUMBAI ==========")

trips = pd.read_csv(
    folder / "trips.txt",
    dtype=str,
    low_memory=False
)

stop_times = pd.read_csv(
    folder / "stop_times_features.csv",
    dtype={"trip_id": str},
    low_memory=False
)

trips = trips[["trip_id", "route_id"]].copy()

stop_times = stop_times[
    ["trip_id", "departure_hour"]
].copy()

stop_times["clock_hour"] = (
    pd.to_numeric(
        stop_times["departure_hour"],
        errors="coerce"
    ) % 24
)

stop_times = stop_times.dropna(subset=["clock_hour"])
stop_times["clock_hour"] = stop_times["clock_hour"].astype(int)

merged = stop_times.merge(
    trips,
    on="trip_id",
    how="inner",
    validate="many_to_one"
)

hourly_activity = (
    merged.groupby(["route_id", "clock_hour"])["trip_id"]
    .nunique()
    .reset_index(name="scheduled_trip_count")
)

output_path = folder / "route_hourly_activity.csv"
hourly_activity.to_csv(output_path, index=False)

print(f"Total route-hour groups: {len(hourly_activity)}")
print(f"Saved file: {output_path}")
print("\nSample results:")
print(hourly_activity.head(10).to_string(index=False))

print("\nMumbai route-wise hourly aggregation completed!")