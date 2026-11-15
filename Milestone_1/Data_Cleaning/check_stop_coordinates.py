import pandas as pd
from pathlib import Path

base = Path("Data")
file_path = base / "mumbai" / "stops.txt"

print("\n--- MUMBAI ---")

if file_path.exists():
    df = pd.read_csv(file_path, nrows=5)

    print("Columns:", df.columns.tolist())

    required = ["stop_id", "stop_lat", "stop_lon"]

    print(
        "Coordinate columns available:",
        all(col in df.columns for col in ["stop_lat", "stop_lon"])
    )
else:
    print("stops.txt not found")