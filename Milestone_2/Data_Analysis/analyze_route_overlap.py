import pandas as pd
from pathlib import Path
from itertools import combinations

folder = Path("Data") / "mumbai"

routes = pd.read_csv(folder / "routes.txt", dtype=str)
trips = pd.read_csv(folder / "trips.txt", dtype=str)
stop_times = pd.read_csv(folder / "stop_times.txt", dtype=str)

trip_routes = trips[["trip_id", "route_id"]].drop_duplicates()
trip_stops = stop_times[["trip_id", "stop_id"]].drop_duplicates()

data = trip_stops.merge(trip_routes, on="trip_id", how="inner")

route_stop_sets = (
    data.groupby("route_id")["stop_id"]
    .apply(set)
    .to_dict()
)

results = []

route_ids = sorted(route_stop_sets.keys())

for route_a, route_b in combinations(route_ids, 2):
    stops_a = route_stop_sets[route_a]
    stops_b = route_stop_sets[route_b]

    shared = stops_a & stops_b

    if not shared:
        continue

    union = stops_a | stops_b
    jaccard = len(shared) / len(union)

    results.append({
        "route_a": route_a,
        "route_b": route_b,
        "shared_stop_count": len(shared),
        "route_a_stop_count": len(stops_a),
        "route_b_stop_count": len(stops_b),
        "jaccard_similarity": round(jaccard, 4)
    })

output = pd.DataFrame(results)

if not output.empty:
    output = output.sort_values(
        ["jaccard_similarity", "shared_stop_count"],
        ascending=False
    )

output_path = folder / "route_overlap_candidates.csv"
output.to_csv(output_path, index=False)

print("\n========== MUMBAI ==========")
print("Routes with trips:", len(route_stop_sets))
print("Route pairs with shared stops:", len(output))
print("Saved:", output_path)

if not output.empty:
    print("\nTop 10 overlap candidates:")
    print(output.head(10).to_string(index=False))