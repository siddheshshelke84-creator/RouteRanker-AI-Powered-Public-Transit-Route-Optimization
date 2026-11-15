from pathlib import Path
import pandas as pd

folder = Path("Data") / "mumbai"

files_and_columns = {
    "routes.txt": "route_id",
    "trips.txt": "trip_id",
    "stops.txt": "stop_id"
}

print("\n========== MUMBAI ==========")

for filename, column in files_and_columns.items():
    df = pd.read_csv(
        folder / filename,
        dtype=str,
        low_memory=False
    )

    duplicates = df[column].duplicated().sum()
    missing_ids = df[column].isna().sum()

    print(f"\nFile: {filename}")
    print(f"Total records: {len(df)}")
    print(f"Duplicate {column} values: {duplicates}")
    print(f"Missing {column} values: {missing_ids}")

print("\nMumbai duplicate ID validation completed!")