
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

print("STEP 1: LOADING GTFS DATA")

trips = pd.read_csv(
    gtfs_folder / "trips.txt",
    dtype=str
)

stop_times = pd.read_csv(
    gtfs_folder / "stop_times.txt",
    dtype=str
)

routes = pd.read_csv(
    gtfs_folder / "routes.txt",
    dtype=str
)

candidate_pairs = [
    ("KDMT_5507", "KDMT_5508"),
    ("KDMT_5684", "KDMT_5685")
]

results = []

print("\nSTEP 2: INSPECTING ROUTE PAIRS")

for route_a, route_b in candidate_pairs:

    for route_id in [route_a, route_b]:

        route_trips = trips[
            trips["route_id"] == route_id
        ].copy()

        route_info = routes[
            routes["route_id"] == route_id
        ]

        print("\n" + "=" * 60)
        print("ROUTE:", route_id)

        if not route_info.empty:
            print("Route information:")
            print(
                route_info[
                    ["route_id", "agency_id",
                     "route_short_name", "route_long_name"]
                ].to_string(index=False)
            )

        print("Scheduled trips:", len(route_trips))

        for _, trip in route_trips.iterrows():

            trip_id = trip["trip_id"]

            trip_stops = stop_times[
                stop_times["trip_id"] == trip_id
            ].copy()

            trip_stops["stop_sequence"] = pd.to_numeric(
                trip_stops["stop_sequence"],
                errors="coerce"
            )

            trip_stops = trip_stops.sort_values(
                "stop_sequence"
            )

            if trip_stops.empty:
                continue

            first_stop = trip_stops.iloc[0]
            last_stop = trip_stops.iloc[-1]

            departure = first_stop.get("departure_time", "")
            arrival = last_stop.get("arrival_time", "")

            sequence = tuple(
                trip_stops["stop_id"].dropna().astype(str)
            )

            print("\nTrip ID:", trip_id)
            print("Service ID:", trip.get("service_id", ""))
            print("Direction ID:", trip.get("direction_id", ""))
            print("Headsign:", trip.get("trip_headsign", ""))
            print("First stop:", first_stop["stop_id"])
            print("Last stop:", last_stop["stop_id"])
            print("Departure:", departure)
            print("Arrival:", arrival)
            print("Total stops:", len(sequence))
            print("Stop sequence:", " -> ".join(sequence))

            results.append({
                "route_id": route_id,
                "trip_id": trip_id,
                "service_id": trip.get("service_id", ""),
                "direction_id": trip.get("direction_id", ""),
                "trip_headsign": trip.get("trip_headsign", ""),
                "first_stop": first_stop["stop_id"],
                "last_stop": last_stop["stop_id"],
                "departure_time": departure,
                "arrival_time": arrival,
                "total_stops": len(sequence),
                "stop_sequence": "|".join(sequence)
            })

print("\nSTEP 3: SAVING INSPECTION RESULTS")

inspection = pd.DataFrame(results)

output_file = output_folder / "trip_sequence_inspection.csv"

inspection.to_csv(output_file, index=False)

print("Total trips inspected:", len(inspection))
print("Saved:", output_file)

print("\nTRIP SEQUENCE INSPECTION: PASS")
