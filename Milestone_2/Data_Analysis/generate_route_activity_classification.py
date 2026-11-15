
from pathlib import Path
import pandas as pd

folder = Path("Data") / "mumbai"

input_file = folder / "route_profiles.csv"
classification_file = folder / "route_activity_classification.csv"
low_activity_file = folder / "low_activity_route_candidates.csv"

df = pd.read_csv(input_file)

df["activity_level"] = pd.cut(
    df["total_trips"],
    bins=[0, 33, 120, float("inf")],
    labels=["Low", "Medium", "High"]
)

df.to_csv(classification_file, index=False)

low_activity = df[
    df["activity_level"] == "Low"
].copy()

low_activity.to_csv(low_activity_file, index=False)

print("ROUTE ACTIVITY CLASSIFICATION")
print(df["activity_level"].value_counts().to_string())

print("\nTotal routes:", len(df))
print("Low activity routes:", len(low_activity))
print("Medium activity routes:", (df["activity_level"] == "Medium").sum())
print("High activity routes:", (df["activity_level"] == "High").sum())

print("\nSaved:", classification_file)
print("Saved:", low_activity_file)
