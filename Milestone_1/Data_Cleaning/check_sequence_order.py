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

df = df.dropna(subset=["trip_id", "stop_sequence"])
df = df.sort_values(["trip_id", "stop_sequence"])

sequence_diff = df.groupby("trip_id")["stop_sequence"].diff()

invalid_order = (sequence_diff <= 0).sum()

print(f"Total records checked: {len(df)}")
print(f"Non-increasing sequence transitions: {invalid_order}")

print("\nMumbai stop sequence order validation completed!")