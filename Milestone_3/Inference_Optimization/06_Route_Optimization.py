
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

output_folder.mkdir(parents=True, exist_ok=True)

candidate_file = output_folder / "inefficient_route_candidates.csv"

print("STEP 1: LOADING INEFFICIENT ROUTE CANDIDATES")

candidates = pd.read_csv(
    candidate_file,
    dtype={"route_id": str}
)

candidate_ids = set(candidates["route_id"].dropna())

print("Candidate routes:", len(candidate_ids))

print("\nSTEP 2: CHECKING GTFS FILES")

required_files = [
    "routes.txt",
    "trips.txt",
    "stop_times.txt",
    "stops.txt"
]

for file_name in required_files:
    file_path = gtfs_folder / file_name

    if not file_path.exists():
        raise FileNotFoundError(f"Missing GTFS file: {file_name}")

    print("FOUND:", file_name)

shapes_available = (gtfs_folder / "shapes.txt").exists()

print("Shapes file available:", shapes_available)

print("\nSTEP 3: LOADING ROUTE AND TRIP DATA")

routes = pd.read_csv(
    gtfs_folder / "routes.txt",
    usecols=["route_id"],
    dtype={"route_id": str}
)

trips = pd.read_csv(
    gtfs_folder / "trips.txt",
    usecols=["route_id", "trip_id"],
    dtype={"route_id": str, "trip_id": str}
)

candidate_trips = trips[
    trips["route_id"].isin(candidate_ids)
].copy()

print("GTFS routes:", len(routes))
print("GTFS trips:", len(trips))
print("Candidate route trips:", len(candidate_trips))

print("\nSTEP 4: READING STOP TIMES FOR CANDIDATE ROUTES")

candidate_trip_ids = set(candidate_trips["trip_id"])

stop_time_chunks = []

for chunk in pd.read_csv(
    gtfs_folder / "stop_times.txt",
    usecols=["trip_id", "stop_id", "stop_sequence"],
    dtype={"trip_id": str, "stop_id": str},
    chunksize=500000
):
    filtered_chunk = chunk[
        chunk["trip_id"].isin(candidate_trip_ids)
    ]

    if not filtered_chunk.empty:
        stop_time_chunks.append(filtered_chunk)

if not stop_time_chunks:
    raise ValueError("No stop-time records found for candidate routes.")

stop_times = pd.concat(
    stop_time_chunks,
    ignore_index=True
)

stop_times["stop_sequence"] = pd.to_numeric(
    stop_times["stop_sequence"],
    errors="coerce"
)

stop_times = stop_times.dropna(
    subset=["stop_sequence"]
)

print("Candidate stop-time records:", len(stop_times))

print("\nSTEP 5: ANALYZING TRIP STOP PATTERNS")

trip_patterns = (
    stop_times.sort_values(["trip_id", "stop_sequence"])
    .groupby("trip_id")
    .agg(
        stop_count=("stop_id", "count"),
        unique_stops=("stop_id", "nunique"),
        stop_sequence_pattern=(
            "stop_id",
            lambda values: "|".join(values.astype(str))
        )
    )
    .reset_index()
)

trip_patterns = trip_patterns.merge(
    candidate_trips,
    on="trip_id",
    how="inner",
    validate="one_to_one"
)

route_summary = (
    trip_patterns.groupby("route_id")
    .agg(
        scheduled_trip_count=("trip_id", "nunique"),
        unique_stops=("unique_stops", "max"),
        average_stops_per_trip=("stop_count", "mean"),
        minimum_stops_per_trip=("stop_count", "min"),
        maximum_stops_per_trip=("stop_count", "max"),
        distinct_trip_patterns=(
            "stop_sequence_pattern",
            "nunique"
        )
    )
    .reset_index()
)

dominant_patterns = (
    trip_patterns.groupby(
        ["route_id", "stop_sequence_pattern"]
    )
    .size()
    .reset_index(name="pattern_trip_count")
    .sort_values(
        ["route_id", "pattern_trip_count"],
        ascending=[True, False]
    )
    .drop_duplicates("route_id")
)

dominant_patterns = dominant_patterns.rename(
    columns={
        "stop_sequence_pattern": "dominant_stop_sequence",
        "pattern_trip_count": "dominant_pattern_trip_count"
    }
)

route_summary = route_summary.merge(
    dominant_patterns[
        [
            "route_id",
            "dominant_stop_sequence",
            "dominant_pattern_trip_count"
        ]
    ],
    on="route_id",
    how="left",
    validate="one_to_one"
)

route_summary["dominant_pattern_share"] = (
    route_summary["dominant_pattern_trip_count"]
    / route_summary["scheduled_trip_count"]
)

print("Routes with stop-time records:", len(route_summary))

print("\nSTEP 6: BUILDING ROUTE STRUCTURE AUDIT")

route_audit = candidates.merge(
    route_summary,
    on="route_id",
    how="left",
    suffixes=("_candidate", "_gtfs"),
    validate="one_to_one"
)

route_audit["gtfs_route_found"] = (
    route_audit["route_id"].isin(routes["route_id"])
)

route_audit["gtfs_trip_found"] = (
    route_audit["scheduled_trip_count"].notna()
)

route_audit.to_csv(
    output_folder / "route_structure_audit.csv",
    index=False
)

trip_patterns.to_csv(
    output_folder / "route_stop_patterns.csv",
    index=False
)

print("\nSTEP 7: VALIDATION SUMMARY")

print("Candidate routes:", len(candidates))
print("Routes found in GTFS:", int(route_audit["gtfs_route_found"].sum()))
print("Routes with trip records:", int(route_audit["gtfs_trip_found"].sum()))
print("Routes with stop-time records:", len(route_summary))

print("\nSHAPES FILE STATUS:", shapes_available)

print("\nTOP 10 ROUTES BY AVERAGE STOPS PER TRIP")

display_columns = [
    "route_id",
    "scheduled_trip_count",
    "unique_stops_gtfs",
    "average_stops_per_trip",
    "distinct_trip_patterns",
    "dominant_pattern_share"
]

print(
    route_audit[display_columns]
    .sort_values(
        "average_stops_per_trip",
        ascending=False
    )
    .head(10)
    .to_string(index=False)
)

print("\nSAVED FILES:")
print(output_folder / "route_structure_audit.csv")
print(output_folder / "route_stop_patterns.csv")

print("\nROUTE STRUCTURE ANALYSIS: PASS")
