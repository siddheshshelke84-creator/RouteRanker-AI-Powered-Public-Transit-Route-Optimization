from pathlib import Path
import pandas as pd

print("\n========== MUMBAI ==========")

file_path = Path("Data") / "mumbai" / "stops.txt"
df = pd.read_csv(file_path, low_memory=False)

df["stop_lat"] = pd.to_numeric(df["stop_lat"], errors="coerce")
df["stop_lon"] = pd.to_numeric(df["stop_lon"], errors="coerce")

missing_lat = df["stop_lat"].isna().sum()
missing_lon = df["stop_lon"].isna().sum()

invalid_lat = (~df["stop_lat"].between(-90, 90)).sum()
invalid_lon = (~df["stop_lon"].between(-180, 180)).sum()

print(f"Total stops: {len(df)}")
print(f"Missing latitude: {missing_lat}")
print(f"Missing longitude: {missing_lon}")
print(f"Invalid latitude values: {invalid_lat}")
print(f"Invalid longitude values: {invalid_lon}")

print("\nMumbai coordinate validation completed!")