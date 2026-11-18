 
from pathlib import Path
import pandas as pd

project_folder = Path(r"D:\RouteRanker")

gtfs_folder = project_folder / "Data" / "mumbai"

output_folder = (
    project_folder
    / "Model_Development"
    / "Inference_Optimization"
    / "Outputs"
)

candidate_file = output_folder / "inefficient_route_candidates.csv"

print("STEP 1: LOADING ROUTE CANDIDATES")

candidates = pd.read_csv(
    candidate_file,
    dtype={"route_id": str}
)

candidate_ids = set(candidates["route_id"].dropna())

print("Candidate routes:", len(candidate_ids))

print("\nSTEP 2: LOADING GTFS DATA")

trips = pd.read_csv(
    gtfs_folder / "trips.txt",
    dtype=str
)

stop_times = pd.read_csv(
    gtfs_folder / "stop_times.txt",
    usecols=["trip_id", "departure_time"],
    dtype=str
)

candidate_trips = trips[
    trips["route_id"].isin(candidate_ids)
].copy()

print("Candidate scheduled trips:", len(candidate_trips))

print("\nSTEP 3: EXTRACTING DEPARTURE TIMES")

first_departures = (
    stop_times
    .dropna(subset=["departure_time"])
    .sort_values("departure_time")
    .drop_duplicates("trip_id", keep="first")
)

candidate_trips = candidate_trips.merge(
    first_departures,
    on="trip_id",
    how="left",
    validate="one_to_one"
)

candidate_trips = candidate_trips.dropna(
    subset=["departure_time"]
).copy()

candidate_trips["departure_hour"] = (
    candidate_trips["departure_time"]
    .str.split(":")
    .str[0]
    .astype(int) % 24
)

print("Trips with departure times:", len(candidate_trips))

print("\nSTEP 4: CLASSIFYING OPERATING PERIODS")

def classify_period(hour):

    if 5 <= hour < 12:
        return "Morning"
    elif 12 <= hour < 17:
        return "Afternoon"
    elif 17 <= hour < 21:
        return "Evening"
    else:
        return "Night"

candidate_trips["time_period"] = (
    candidate_trips["departure_hour"]
    .apply(classify_period)
)

print("\nSTEP 5: CALCULATING ROUTE FREQUENCY")

frequency = (
    candidate_trips
    .groupby(["route_id", "time_period"])
    .agg(
        scheduled_trips=("trip_id", "nunique"),
        active_hours=("departure_hour", "nunique")
    )
    .reset_index()
)

frequency["trips_per_active_hour"] = (
    frequency["scheduled_trips"]
    / frequency["active_hours"]
)

frequency.to_csv(
    output_folder / "route_frequency_by_period.csv",
    index=False
)

print("Frequency records:", len(frequency))

print("\nSTEP 6: CREATING ROUTE FREQUENCY SUMMARY")

summary = (
    candidate_trips
    .groupby("route_id")
    .agg(
        total_scheduled_trips=("trip_id", "nunique"),
        first_departure_hour=("departure_hour", "min"),
        last_departure_hour=("departure_hour", "max"),
        active_departure_hours=("departure_hour", "nunique")
    )
    .reset_index()
)

summary["trips_per_active_hour"] = (
    summary["total_scheduled_trips"]
    / summary["active_departure_hours"]
)

summary = summary.merge(
    candidates[["route_id", "total_trips"]],
    on="route_id",
    how="left"
)

summary["frequency_review_status"] = (
    summary["total_scheduled_trips"]
    .apply(
        lambda x: "Low Scheduled Frequency"
        if x <= 5 else "Regular Frequency Review"
    )
)

summary = summary.sort_values(
    "total_scheduled_trips"
)

summary.to_csv(
    output_folder / "route_frequency_summary.csv",
    index=False
)

print("\nSTEP 7: FREQUENCY ANALYSIS RESULTS")

print("Routes analyzed:", len(summary))

print("\nFREQUENCY REVIEW DISTRIBUTION")

print(
    summary["frequency_review_status"]
    .value_counts()
    .to_string()
)

print("\nTOP 10 ROUTES WITH LOWEST SCHEDULED FREQUENCY")

display_columns = [
    "route_id",
    "total_scheduled_trips",
    "active_departure_hours",
    "trips_per_active_hour",
    "frequency_review_status"
]

print(
    summary[display_columns]
    .head(10)
    .to_string(index=False)
)

print("\nSTEP 8: SAVING OUTPUTS")

print(output_folder / "route_frequency_by_period.csv")
print(output_folder / "route_frequency_summary.csv")

print("\nTRIP FREQUENCY ANALYSIS: PASS")
