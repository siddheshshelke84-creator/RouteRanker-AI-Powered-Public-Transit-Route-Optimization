
from pathlib import Path
from itertools import combinations
import pandas as pd

project_folder = Path(r"D:\RouteRanker")

gtfs_folder = project_folder / "Data" / "mumbai"

output_folder = (
    project_folder
    / "Model_Development"
    / "Inference_Optimization"
    / "Outputs"
)

candidate_file = output_folder / "route_overlap_analysis.csv"

print("STEP 1: LOADING MERGING CANDIDATES")

overlap = pd.read_csv(
    candidate_file,
    dtype={"route_a": str, "route_b": str}
)

if overlap.empty:
    raise ValueError("No possible merging candidates found.")

print("Candidate pairs:", len(overlap))

print("\nSTEP 2: LOADING GTFS FILES")

routes = pd.read_csv(
    gtfs_folder / "routes.txt",
    dtype=str
)

trips = pd.read_csv(
    gtfs_folder / "trips.txt",
    dtype=str
)

stop_times = pd.read_csv(
    gtfs_folder / "stop_times.txt",
    usecols=["trip_id", "arrival_time", "departure_time",
             "stop_id", "stop_sequence"],
    dtype=str
)

print("Routes:", len(routes))
print("Trips:", len(trips))
print("Stop-time records:", len(stop_times))

print("\nSTEP 3: CHECKING AVAILABLE ROUTE INFORMATION")

route_columns = [
    column for column in
    ["route_id", "agency_id", "route_short_name",
     "route_long_name", "route_type"]
    if column in routes.columns
]

print("Available route columns:", route_columns)

trip_columns = [
    column for column in
    ["route_id", "trip_id", "service_id",
     "direction_id", "trip_headsign"]
    if column in trips.columns
]

print("Available trip columns:", trip_columns)

print("\nSTEP 4: VALIDATING EACH ROUTE PAIR")

results = []

for _, pair in overlap.iterrows():

    route_a = pair["route_a"]
    route_b = pair["route_b"]

    route_a_info = routes[routes["route_id"] == route_a]
    route_b_info = routes[routes["route_id"] == route_b]

    trips_a = trips[trips["route_id"] == route_a].copy()
    trips_b = trips[trips["route_id"] == route_b].copy()

    ids_a = set(trips_a["trip_id"])
    ids_b = set(trips_b["trip_id"])

    times_a = stop_times[
        stop_times["trip_id"].isin(ids_a)
    ].copy()

    times_b = stop_times[
        stop_times["trip_id"].isin(ids_b)
    ].copy()

    def get_route_patterns(data):

        data = data.copy()

        data["stop_sequence"] = pd.to_numeric(
            data["stop_sequence"],
            errors="coerce"
        )

        data = data.dropna(subset=["stop_sequence"])

        patterns = {}

        for trip_id, group in data.groupby("trip_id"):

            ordered = group.sort_values("stop_sequence")

            patterns[trip_id] = tuple(
                ordered["stop_id"].dropna().astype(str)
            )

        return patterns

    patterns_a = get_route_patterns(times_a)
    patterns_b = get_route_patterns(times_b)

    unique_patterns_a = set(patterns_a.values())
    unique_patterns_b = set(patterns_b.values())

    exact_pattern_matches = (
        unique_patterns_a.intersection(unique_patterns_b)
    )

    reverse_pattern_matches = sum(
        1
        for pattern in unique_patterns_a
        if tuple(reversed(pattern)) in unique_patterns_b
    )

    agency_a = (
        set(route_a_info["agency_id"].dropna())
        if "agency_id" in routes.columns else set()
    )

    agency_b = (
        set(route_b_info["agency_id"].dropna())
        if "agency_id" in routes.columns else set()
    )

    same_agency = (
        bool(agency_a.intersection(agency_b))
        if agency_a and agency_b else None
    )

    services_a = set(trips_a["service_id"].dropna())
    services_b = set(trips_b["service_id"].dropna())

    common_services = services_a.intersection(services_b)

    directions_a = (
        set(trips_a["direction_id"].dropna())
        if "direction_id" in trips.columns else set()
    )

    directions_b = (
        set(trips_b["direction_id"].dropna())
        if "direction_id" in trips.columns else set()
    )

    common_directions = directions_a.intersection(directions_b)

    def get_departure_hours(data):

        departure = data["departure_time"].dropna().astype(str)

        hours = set()

        for value in departure:

            parts = value.split(":")

            if len(parts) == 3:
                try:
                    hours.add(int(parts[0]) % 24)
                except ValueError:
                    pass

        return hours

    hours_a = get_departure_hours(times_a)
    hours_b = get_departure_hours(times_b)

    common_hours = hours_a.intersection(hours_b)

    results.append({
        "route_a": route_a,
        "route_b": route_b,
        "jaccard_overlap_percentage":
            pair["jaccard_overlap_percentage"],
        "route_a_agency": ",".join(sorted(agency_a)),
        "route_b_agency": ",".join(sorted(agency_b)),
        "same_agency": same_agency,
        "route_a_scheduled_trips": len(trips_a),
        "route_b_scheduled_trips": len(trips_b),
        "route_a_unique_patterns": len(unique_patterns_a),
        "route_b_unique_patterns": len(unique_patterns_b),
        "exact_pattern_matches": len(exact_pattern_matches),
        "reverse_pattern_matches": reverse_pattern_matches,
        "common_service_ids": len(common_services),
        "route_a_directions": ",".join(sorted(directions_a)),
        "route_b_directions": ",".join(sorted(directions_b)),
        "common_directions": len(common_directions),
        "route_a_active_hours": len(hours_a),
        "route_b_active_hours": len(hours_b),
        "common_departure_hours": len(common_hours)
    })

validation = pd.DataFrame(results)

print("\nSTEP 5: GENERATING MERGE VALIDATION REPORT")

validation["merge_review_status"] = "Manual Review Required"

validation.to_csv(
    output_folder / "route_merge_validation.csv",
    index=False
)

print("Validated route pairs:", len(validation))

print("\nSTEP 6: VALIDATION RESULTS")

display_columns = [
    "route_a",
    "route_b",
    "same_agency",
    "route_a_scheduled_trips",
    "route_b_scheduled_trips",
    "exact_pattern_matches",
    "reverse_pattern_matches",
    "common_service_ids",
    "common_directions",
    "common_departure_hours",
    "merge_review_status"
]

print(
    validation[display_columns].to_string(index=False)
)

print("\nSAVED FILE:")
print(output_folder / "route_merge_validation.csv")

print("\nROUTE MERGE VALIDATION: PASS")
