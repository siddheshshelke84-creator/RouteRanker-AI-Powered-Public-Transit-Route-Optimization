from pathlib import Path
import pandas as pd

print("\n========== MUMBAI ==========")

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

routes_with_trips = route_ids & trip_route_ids
routes_without_trips = route_ids - trip_route_ids
trip_routes_not_in_routes = trip_route_ids - route_ids

print(f"Total routes in routes.txt: {len(route_ids)}")
print(f"Routes with trips: {len(routes_with_trips)}")
print(f"Routes without trips: {len(routes_without_trips)}")
print(f"Trip route IDs missing from routes.txt: {len(trip_routes_not_in_routes)}")

if routes_without_trips:
    print("Sample routes without trips:")
    print(sorted(routes_without_trips)[:10])

print("\nRoute coverage validation completed!")