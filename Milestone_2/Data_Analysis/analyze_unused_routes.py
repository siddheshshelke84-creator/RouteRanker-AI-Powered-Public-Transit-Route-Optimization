from pathlib import Path
import pandas as pd

file_path = Path("Data") / "mumbai" / "routes_without_trips.csv"

df = pd.read_csv(file_path, dtype=str)

print("Total routes without trips:", len(df))

print("\nRoutes without trips by agency:")

agency_summary = (
    df.groupby("agency_id")
    .size()
    .reset_index(name="routes_without_trips")
    .sort_values("routes_without_trips", ascending=False)
)

print(agency_summary.to_string(index=False))

output_path = Path("Data") / "mumbai" / "routes_without_trips_by_agency.csv"
agency_summary.to_csv(output_path, index=False)

print(f"\nAgency summary saved to: {output_path}")