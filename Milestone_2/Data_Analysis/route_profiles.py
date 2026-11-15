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
    dtype={"trip_id": str, "stop_id": str},
    low_memory=False
)

trip_counts = (
    trips.groupby("route_id")["trip_id"]
    .nunique()
    .reset_index(name="total_trips")
)

route_stops = stop_times[
    ["trip_id", "stop_id"]
].merge(
    trips[["trip_id", "route_id"]],
    on="trip_id",
    how="inner",
    validate="many_to_one"
)

stop_counts = (
    route_stops.groupby("route_id")["stop_id"]
    .nunique()
    .reset_index(name="unique_stops")
)

profiles = trip_counts.merge(
    stop_counts,
    on="route_id",
    how="left",
    validate="one_to_one"
)

output_path = folder / "route_profiles.csv"
profiles.to_csv(output_path, index=False)

print(f"Total routes profiled: {len(profiles)}")
print(f"Saved file: {output_path}")
print("\nSample results:")
print(profiles.head(10).to_string(index=False))

print("\nMumbai route profiling completed!")