from pathlib import Path
import pandas as pd
from math import radians, sin, cos, asin, sqrt

BASE = Path("Data")
folder = BASE / "mumbai"

def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(
        radians, [lat1, lon1, lat2, lon2]
    )

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        sin(dlat / 2) ** 2
        + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    )

    return 6371 * 2 * asin(sqrt(a))


print("\n--- MUMBAI ---")

trips_file = folder / "trips.txt"
stop_times_file = folder / "stop_times.txt"
stops_file = folder / "stops.txt"

trips = pd.read_csv(trips_file)
stop_times = pd.read_csv(stop_times_file)
stops = pd.read_csv(stops_file)

trips = trips[["route_id", "trip_id"]].drop_duplicates()

stop_times = stop_times[
    ["trip_id", "stop_id", "stop_sequence"]
]

stops = stops[["stop_id", "stop_lat", "stop_lon"]]
stops = stops.drop_duplicates("stop_id")

data = stop_times.merge(stops, on="stop_id", how="left")
data = data.merge(trips, on="trip_id", how="inner")

data = data.dropna(
    subset=["stop_lat", "stop_lon", "stop_sequence"]
)

data = data.sort_values(["trip_id", "stop_sequence"])

data["next_lat"] = data.groupby("trip_id")["stop_lat"].shift(-1)
data["next_lon"] = data.groupby("trip_id")["stop_lon"].shift(-1)

valid = data.dropna(subset=["next_lat", "next_lon"]).copy()

valid["segment_km"] = valid.apply(
    lambda row: haversine_km(
        row["stop_lat"],
        row["stop_lon"],
        row["next_lat"],
        row["next_lon"]
    ),
    axis=1
)

trip_lengths = (
    valid.groupby(["route_id", "trip_id"])["segment_km"]
    .sum()
    .reset_index(name="estimated_trip_distance_km")
)

route_lengths = (
    trip_lengths.groupby("route_id")["estimated_trip_distance_km"]
    .median()
    .reset_index(name="median_estimated_trip_distance_km")
)

output_file = folder / "route_length_estimates.csv"
route_lengths.to_csv(output_file, index=False)

print("Routes estimated:", len(route_lengths))
print("Saved:", output_file)
print("Note: These are straight-line stop distances, not road-route lengths.")