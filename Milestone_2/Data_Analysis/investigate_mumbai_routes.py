from pathlib import Path
import pandas as pd

folder = Path("Data") / "mumbai"

routes = pd.read_csv(
    folder / "routes.txt",
    dtype=str,
    low_memory=False
)

trips = pd.read_csv(
    folder / "trips.txt",
    dtype=str,
    low_memory=False
)

route_ids = set(routes["route_id"].dropna())
trip_route_ids = set(trips["route_id"].dropna())

routes_without_trips = sorted(route_ids - trip_route_ids)

unused_routes = routes[
    routes["route_id"].isin(routes_without_trips)
].copy()

print("Total routes without trips:", len(unused_routes))

print("\nSample of 20 routes without trips:")
print(unused_routes.head(20).to_string(index=False))

output_path = folder / "routes_without_trips.csv"
unused_routes.to_csv(output_path, index=False)

print(f"\nComplete list saved to: {output_path}")