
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

print("STEP 1: LOADING CANDIDATE ROUTES")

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
    usecols=["trip_id", "stop_sequence", "departure_time"],
    dtype=str
)

candidate_trips = trips[
    trips["route_id"].isin(candidate_ids)
].copy()

print("Candidate scheduled trips:", len(candidate_trips))

print("\nSTEP 3: EXTRACTING FIRST DEPARTURE OF EACH TRIP")

stop_times["stop_sequence"] = pd.to_numeric(
    stop_times["stop_sequence"],
    errors="coerce"
)

first_departures = (
    stop_times
    .dropna(subset=["departure_time", "stop_sequence"])
    .sort_values("stop_sequence")
    .drop_duplicates("trip_id", keep="first")
    [["trip_id", "departure_time"]]
)

departures = candidate_trips.merge(
    first_departures,
    on="trip_id",
    how="inner",
    validate="one_to_one"
)

def convert_gtfs_time(value):

    parts = str(value).split(":")

    if len(parts) != 3:
        return None

    try:
        hours = int(parts[0])
        minutes = int(parts[1])
        seconds = int(parts[2])

        if minutes > 59 or seconds > 59:
            return None

        return hours * 3600 + minutes * 60 + seconds

    except ValueError:
        return None

departures["departure_seconds"] = (
    departures["departure_time"]
    .apply(convert_gtfs_time)
)

departures = departures.dropna(
    subset=["departure_seconds"]
).copy()

departures["departure_seconds"] = (
    departures["departure_seconds"].astype(int)
)

print("Valid scheduled departures:", len(departures))

print("\nSTEP 4: CALCULATING DEPARTURE INTERVALS")

departures = departures.sort_values(
    ["route_id", "service_id", "direction_id", "departure_seconds"]
)

departures["headway_minutes"] = (
    departures.groupby(
        ["route_id", "service_id", "direction_id"]
    )["departure_seconds"]
    .diff()
    / 60
)

headway_records = departures.dropna(
    subset=["headway_minutes"]
).copy()

print("Headway records:", len(headway_records))

print("\nSTEP 5: GENERATING ROUTE HEADWAY SUMMARY")

summary = (
    headway_records
    .groupby("route_id")
    .agg(
        departure_intervals=("headway_minutes", "count"),
        average_headway_minutes=("headway_minutes", "mean"),
        median_headway_minutes=("headway_minutes", "median"),
        minimum_headway_minutes=("headway_minutes", "min"),
        maximum_headway_minutes=("headway_minutes", "max")
    )
    .reset_index()
)

summary["average_headway_minutes"] = (
    summary["average_headway_minutes"].round(2)
)

summary["median_headway_minutes"] = (
    summary["median_headway_minutes"].round(2)
)

summary["minimum_headway_minutes"] = (
    summary["minimum_headway_minutes"].round(2)
)

summary["maximum_headway_minutes"] = (
    summary["maximum_headway_minutes"].round(2)
)

summary = summary.merge(
    candidates[["route_id"]],
    on="route_id",
    how="right",
    validate="one_to_one"
)

summary["departure_intervals"] = (
    summary["departure_intervals"].fillna(0).astype(int)
)

summary.to_csv(
    output_folder / "route_headway_summary.csv",
    index=False
)

print("Routes in headway summary:", len(summary))

print("\nSTEP 6: IDENTIFYING LARGE DEPARTURE GAPS")

large_gaps = headway_records[
    headway_records["headway_minutes"] >= 60
].copy()

large_gaps.to_csv(
    output_folder / "large_departure_gaps.csv",
    index=False
)

print("Departure gaps of 60 minutes or more:", len(large_gaps))

print("\nSTEP 7: DISPLAYING HEADWAY RESULTS")

display_columns = [
    "route_id",
    "departure_intervals",
    "average_headway_minutes",
    "median_headway_minutes",
    "minimum_headway_minutes",
    "maximum_headway_minutes"
]

print(
    summary.sort_values(
        "average_headway_minutes",
        ascending=False,
        na_position="last"
    )[display_columns]
    .head(15)
    .to_string(index=False)
)

print("\nSTEP 8: SAVING OUTPUTS")

print(output_folder / "route_headway_summary.csv")
print(output_folder / "large_departure_gaps.csv")

print("\nTRIP HEADWAY ANALYSIS: PASS")
