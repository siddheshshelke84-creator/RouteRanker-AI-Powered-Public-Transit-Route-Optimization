import pandas as pd
from pathlib import Path

base = Path("Data")
folder = base / "mumbai"

print("\n--- MUMBAI ---")

trips_file = folder / "trips.txt"
stop_times_file = folder / "stop_times.txt"

if trips_file.exists() and stop_times_file.exists():
    trips = pd.read_csv(trips_file, nrows=5)
    stop_times = pd.read_csv(stop_times_file, nrows=5)

    print("trips.txt columns:", trips.columns.tolist())
    print("stop_times.txt columns:", stop_times.columns.tolist())
else:
    print("Required files not found")