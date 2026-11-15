from pathlib import Path
import pandas as pd

files = [
    "routes.txt",
    "trips.txt",
    "stop_times.txt",
    "stops.txt",
    "calendar.txt"
]

source_folder = Path("Data") / "mumbai"
cleaned_folder = source_folder / "cleaned"
cleaned_folder.mkdir(parents=True, exist_ok=True)

print("\n========== MUMBAI ==========")

for filename in files:
    input_path = source_folder / filename
    output_path = cleaned_folder / filename

    df = pd.read_csv(
        input_path,
        dtype=str,
        low_memory=False
    )

    original_rows = len(df)
    original_columns = len(df.columns)

    empty_columns = df.columns[df.isna().all()].tolist()
    cleaned_df = df.dropna(axis=1, how="all")

    cleaned_df.to_csv(output_path, index=False)

    print(f"\nFile: {filename}")
    print(f"Rows retained: {original_rows}")
    print(f"Columns before cleaning: {original_columns}")
    print(f"Columns after cleaning: {len(cleaned_df.columns)}")
    print(f"Fully empty columns removed: {empty_columns}")
    print(f"Saved: {output_path}")

print("\nMumbai GTFS cleaning copies created successfully!")