
from pathlib import Path
from itertools import combinations
import pandas as pd

project_folder = Path(r"D:\RouteRanker")

output_folder = (
    project_folder
    / "Model_Development"
    / "Inference_Optimization"
    / "Outputs"
)

candidate_file = output_folder / "inefficient_route_candidates.csv"
pattern_file = output_folder / "route_stop_patterns.csv"

print("STEP 1: LOADING ROUTE DATA")

candidates = pd.read_csv(
    candidate_file,
    dtype={"route_id": str}
)

trip_patterns = pd.read_csv(
    pattern_file,
    dtype={"route_id": str, "trip_id": str}
)

required_columns = {"route_id", "stop_sequence_pattern"}

if not required_columns.issubset(trip_patterns.columns):
    raise ValueError(
        f"Missing required columns: "
        f"{required_columns - set(trip_patterns.columns)}"
    )

print("Candidate routes:", candidates["route_id"].nunique())
print("Trip patterns:", len(trip_patterns))

print("\nSTEP 2: BUILDING ROUTE STOP SETS")

route_stops = {}

for route_id, group in trip_patterns.groupby("route_id"):

    stops = set()

    for pattern in group["stop_sequence_pattern"].dropna():
        stops.update(
            stop.strip()
            for stop in str(pattern).split("|")
            if stop.strip()
        )

    route_stops[route_id] = stops

print("Routes with stop data:", len(route_stops))

print("\nSTEP 3: COMPARING ROUTE PAIRS")

results = []

for route_a, route_b in combinations(sorted(route_stops), 2):

    stops_a = route_stops[route_a]
    stops_b = route_stops[route_b]

    common_stops = stops_a.intersection(stops_b)
    union_stops = stops_a.union(stops_b)

    jaccard = (
        len(common_stops) / len(union_stops) * 100
        if union_stops else 0
    )

    containment_a = (
        len(common_stops) / len(stops_a) * 100
        if stops_a else 0
    )

    containment_b = (
        len(common_stops) / len(stops_b) * 100
        if stops_b else 0
    )

    results.append({
        "route_a": route_a,
        "route_b": route_b,
        "stops_route_a": len(stops_a),
        "stops_route_b": len(stops_b),
        "common_stops": len(common_stops),
        "jaccard_overlap_percentage": round(jaccard, 2),
        "route_a_containment_percentage": round(containment_a, 2),
        "route_b_containment_percentage": round(containment_b, 2)
    })

overlap_results = pd.DataFrame(results)

print("Route pairs compared:", len(overlap_results))

print("\nSTEP 4: CLASSIFYING SIMILARITY")

def classify_overlap(value):
    if value >= 70:
        return "High Similarity"
    elif value >= 40:
        return "Moderate Similarity"
    else:
        return "Low Similarity"

overlap_results["similarity_category"] = (
    overlap_results["jaccard_overlap_percentage"]
    .apply(classify_overlap)
)

overlap_results = overlap_results.sort_values(
    "jaccard_overlap_percentage",
    ascending=False
)

print("\nSTEP 5: IDENTIFYING POSSIBLE MERGING CANDIDATES")

possible_candidates = overlap_results[
    (overlap_results["jaccard_overlap_percentage"] >= 40)
    & (overlap_results["common_stops"] >= 5)
].copy()

possible_candidates.to_csv(
    output_folder / "route_overlap_analysis.csv",
    index=False
)

overlap_results.to_csv(
    output_folder / "all_route_pair_similarities.csv",
    index=False
)

print("Possible route pairs:", len(possible_candidates))

print("\nTOP 10 ROUTE PAIRS")

display_columns = [
    "route_a",
    "route_b",
    "common_stops",
    "jaccard_overlap_percentage",
    "route_a_containment_percentage",
    "route_b_containment_percentage",
    "similarity_category"
]

print(
    overlap_results[display_columns]
    .head(10)
    .to_string(index=False)
)

print("\nSIMILARITY CATEGORY SUMMARY")

print(
    overlap_results["similarity_category"]
    .value_counts()
    .to_string()
)

print("\nSAVED FILES:")
print(output_folder / "route_overlap_analysis.csv")
print(output_folder / "all_route_pair_similarities.csv")

print("\nROUTE OVERLAP ANALYSIS: PASS")
