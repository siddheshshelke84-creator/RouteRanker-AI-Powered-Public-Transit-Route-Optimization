from pathlib import Path
import pandas as pd

folder = Path("Data") / "mumbai"

calendar = pd.read_csv(
    folder / "calendar.txt",
    dtype=str
)

trips = pd.read_csv(
    folder / "trips.txt",
    dtype=str
)

print("\n========== MUMBAI ==========")

print("\nCalendar service information:")
print(calendar.to_string(index=False))

print("\nTrip service_id examples:")
print(trips["service_id"].drop_duplicates().head(10).to_list())

print("\nNumber of unique service_id values in trips:")
print(trips["service_id"].nunique())