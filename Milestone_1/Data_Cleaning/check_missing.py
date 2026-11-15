from pathlib import Path
import pandas as pd

data_folder = Path("Data") / "mumbai"

files = [
    "routes.txt",
    "trips.txt",
    "stop_times.txt",
    "stops.txt",
    "calendar.txt"
]

print("\n========== MUMBAI ==========")

for filename in files:
    path = data_folder / filename
    df = pd.read_csv(path, low_memory=False)

    print(f"\n--- {filename} ---")

    for column in df.columns:
        missing = df[column].isna().sum()

        if missing > 0:
            percentage = (missing / len(df)) * 100

            print(f"Column: {column}")
            print(f"Missing values: {missing}")
            print(f"Percentage missing: {percentage:.2f}%")

print("\nMumbai missing value analysis completed!")