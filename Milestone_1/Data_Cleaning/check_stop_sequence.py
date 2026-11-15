from pathlib import Path
import pandas as pd

print("\n========== MUMBAI ==========")

file_path = Path("Data") / "mumbai" / "stop_times.txt"

df = pd.read_csv(
    file_path,
    usecols=["trip_id", "stop_sequence"],
    dtype={"trip_id": str},
    low_memory=False
)

df["stop_sequence"] = pd.to_numeric(
    df["stop_sequence"],
    errors="coerce"
)

missing_sequence = df["stop_sequence"].isna().sum()

duplicate_sequence = df.duplicated(
    subset=["trip_id", "stop_sequence"]
).sum()

print(f"Total records: {len(df)}")
print(f"Missing/invalid stop_sequence: {missing_sequence}")
print(f"Duplicate sequence within same trip: {duplicate_sequence}")

print("\nMumbai stop sequence validation completed!")