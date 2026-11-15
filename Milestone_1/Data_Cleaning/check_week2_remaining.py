from pathlib import Path
import pandas as pd

base = Path("Data")
folder = base / "mumbai"

print("RouteRanker - Week 2 Checks")

print("\n--- MUMBAI ---")

freq = folder / "frequencies.txt"
calendar = folder / "calendar.txt"

print("frequencies.txt exists:", freq.exists())
print("calendar.txt exists:", calendar.exists())

if calendar.exists():
    df = pd.read_csv(calendar)
    print("Calendar columns:", df.columns.tolist())
    print(df.to_string(index=False))