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

print("\n" + "=" * 40)
print("CITY: MUMBAI")
print("=" * 40)

for filename in files:
    file_path = data_folder / filename

    if not file_path.exists():
        print(f"\nFILE NOT FOUND: {file_path}")
        continue

    df = pd.read_csv(file_path, low_memory=False)

    print(f"\nFile: {filename}")
    print("Rows and columns:", df.shape)
    print("Column names:", df.columns.tolist())
    print("First 5 records:")
    print(df.head())
    print("Data types:")
    print(df.dtypes)
    print("Missing values:")
    print(df.isnull().sum())
    print("Duplicate rows:", df.duplicated().sum())

print("\nMumbai GTFS inspection completed!")