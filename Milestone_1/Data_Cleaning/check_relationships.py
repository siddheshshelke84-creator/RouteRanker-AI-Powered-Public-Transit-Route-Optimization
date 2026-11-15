from pathlib import Path
import pandas as pd

print("\n========== MUMBAI ==========")

data_folder = Path("Data") / "mumbai"

routes = pd.read_csv(data_folder / "routes.txt")
trips = pd.read_csv(data_folder / "trips.txt")
stop_times = pd.read_csv(data_folder / "stop_times.txt")
stops = pd.read_csv(data_folder / "stops.txt")
calendar = pd.read_csv(data_folder / "calendar.txt")

unknown_routes = ~trips["route_id"].isin(routes["route_id"])
unknown_trips = ~stop_times["trip_id"].isin(trips["trip_id"])
unknown_stops = ~stop_times["stop_id"].isin(stops["stop_id"])
unknown_services = ~trips["service_id"].isin(calendar["service_id"])

print("Unknown route IDs:", unknown_routes.sum())
print("Unknown trip IDs:", unknown_trips.sum())
print("Unknown stop IDs:", unknown_stops.sum())
print("Unknown service IDs:", unknown_services.sum())

print("\nMumbai relationship validation completed!")