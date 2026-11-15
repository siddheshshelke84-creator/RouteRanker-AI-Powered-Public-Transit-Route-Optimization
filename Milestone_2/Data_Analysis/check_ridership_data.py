
import pandas as pd
from pathlib import Path

project_path = Path(__file__).resolve().parent.parent
data_path = project_path / "Data" / "mumbai"

keywords = [
    "passenger",
    "ridership",
    "boarding",
    "alighting",
    "ons",
    "offs",
    "tap",
    "ticket",
    "fare",
    "count"
]

print("MUMBAI RIDERSHIP DATA AVAILABILITY CHECK")
print("=" * 50)

files = list(data_path.glob("*.txt")) + list(data_path.glob("*.csv"))

print("\nTotal Data Files Found:", len(files))

candidate_files = []

for file in files:
    try:
        df = pd.read_csv(file, nrows=5, dtype=str)
        columns = [str(col) for col in df.columns]

        matches = [
            col for col in columns
            if any(word in col.lower() for word in keywords)
        ]

        if matches:
            candidate_files.append(file.name)
            print("\nPossible Ridership Data:", file.name)
            print("Matching Columns:", matches)

    except Exception as error:
        print("\nCould not inspect:", file.name)
        print("Reason:", error)

print("\n" + "=" * 50)

if candidate_files:
    print("POSSIBLE RIDERSHIP DATA FILES FOUND")
else:
    print("NO OBVIOUS RIDERSHIP DATA FOUND IN GTFS FILES")

print("\nData Availability Check Completed!")
