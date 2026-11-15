import pandas as pd
from pathlib import Path

folder = Path("Data") / "mumbai"
file_path = folder / "route_hourly_activity.csv"

df = pd.read_csv(file_path)

print("\n========== MUMBAI ==========")

normal = df[df["departure_hour"].between(0, 23)].copy()
unusual = df[~df["departure_hour"].between(0, 23)].copy()

print("Total route-hour records:", len(df))
print("Records with hours 0-23:", len(normal))
print("Records outside 0-23:", len(unusual))

hourly = (
    normal.groupby("departure_hour")["scheduled_trip_count"]
    .sum()
    .reindex(range(24), fill_value=0)
)

print("\nHourly trip activity (0-23):")
print(hourly.to_string())

print("\nTop 5 hours:")
print(hourly.sort_values(ascending=False).head(5).to_string())

output = folder / "hourly_activity_summary.csv"

hourly.rename("total_scheduled_trip_count").rename_axis(
    "departure_hour"
).reset_index().to_csv(output, index=False)

print("Saved:", output)

if not unusual.empty:
    unusual_output = folder / "unusual_hour_records.csv"
    unusual.to_csv(unusual_output, index=False)
    print("Unusual records saved:", unusual_output)

print("\nMumbai peak hour analysis completed.")