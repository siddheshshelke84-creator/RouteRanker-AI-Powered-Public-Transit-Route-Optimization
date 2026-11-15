from pathlib import Path
import pandas as pd

print("\n========== MUMBAI ==========")

file_path = Path("Data") / "mumbai" / "stop_times.txt"

df = pd.read_csv(
    file_path,
    dtype=str,
    low_memory=False
)

def to_seconds(value):
    if pd.isna(value):
        return None

    parts = value.split(":")
    if len(parts) != 3:
        return None

    hours, minutes, seconds = map(int, parts)
    return hours * 3600 + minutes * 60 + seconds

arrival_seconds = df["arrival_time"].map(to_seconds)
departure_seconds = df["departure_time"].map(to_seconds)

invalid_order = (
    departure_seconds.notna()
    & arrival_seconds.notna()
    & (departure_seconds < arrival_seconds)
)

print(f"Total records: {len(df)}")
print(f"Departure earlier than arrival: {invalid_order.sum()}")

if invalid_order.any():
    print("Sample records to inspect:")
    print(
        df.loc[
            invalid_order,
            ["trip_id", "stop_id", "arrival_time", "departure_time"]
        ].head(5).to_string(index=False)
    )

print("\nMumbai arrival/departure logical check completed!")