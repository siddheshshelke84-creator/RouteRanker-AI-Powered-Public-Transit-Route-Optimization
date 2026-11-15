import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

folder = Path("Data") / "mumbai"
activity_file = folder / "route_hourly_activity.csv"

df = pd.read_csv(activity_file)

df = df[df["clock_hour"].between(0, 23)].copy()
df["clock_hour"] = df["clock_hour"].astype(int)

hourly = (
    df.groupby("clock_hour")["scheduled_trip_count"]
    .sum()
    .reindex(range(24), fill_value=0)
    .reset_index(name="total_scheduled_trip_count")
)

hourly.to_csv(
    folder / "hourly_activity_summary.csv",
    index=False
)

plt.figure(figsize=(10, 5))
plt.plot(
    hourly["clock_hour"],
    hourly["total_scheduled_trip_count"],
    marker="o"
)
plt.xticks(range(24))
plt.xlabel("Clock Hour")
plt.ylabel("Sum of Scheduled Trip Counts")
plt.title("Mumbai - Hourly Route Activity")
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(
    folder / "hourly_activity_line_chart.png",
    dpi=150
)
plt.close()

top_routes = (
    df.groupby("route_id")["scheduled_trip_count"]
    .sum()
    .nlargest(20)
    .index
)

heat_data = (
    df[df["route_id"].isin(top_routes)]
    .pivot_table(
        index="route_id",
        columns="clock_hour",
        values="scheduled_trip_count",
        aggfunc="sum",
        fill_value=0
    )
    .reindex(columns=range(24), fill_value=0)
)

plt.figure(figsize=(14, 8))
sns.heatmap(
    heat_data,
    cmap="YlOrRd",
    linewidths=0.1
)
plt.xlabel("Clock Hour")
plt.ylabel("Route ID")
plt.title("Mumbai - Top 20 Routes by Hour")
plt.tight_layout()
plt.savefig(
    folder / "route_hourly_heatmap.png",
    dpi=150
)
plt.close()

print("Mumbai: charts and hourly summary saved successfully")
print("\nMumbai visualizations completed!")