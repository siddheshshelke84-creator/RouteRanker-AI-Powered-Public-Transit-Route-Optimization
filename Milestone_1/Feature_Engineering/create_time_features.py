from pathlib import Path
import pandas as pd

def get_time_period(hour):
    clock_hour = hour % 24

    if clock_hour < 6:
        return "Night"
    elif clock_hour < 12:
        return "Morning"
    elif clock_hour < 17:
        return "Afternoon"
    elif clock_hour < 21:
        return "Evening"
    else:
        return "Night"


folder = Path("Data") / "mumbai"

input_path = folder / "stop_times.txt"
output_path = folder / "stop_times_features.csv"

print("\n========== MUMBAI ==========")

df = pd.read_csv(input_path, low_memory=False)

df["arrival_hour"] = (
    df["arrival_time"].str.split(":").str[0].astype("int16")
)

df["departure_hour"] = (
    df["departure_time"].str.split(":").str[0].astype("int16")
)

df["arrival_period"] = df["arrival_hour"].map(get_time_period)
df["departure_period"] = df["departure_hour"].map(get_time_period)

df.to_csv(output_path, index=False)

print(f"Total records: {len(df)}")
print("New features created successfully!")
print(f"Saved file: {output_path}")

print("\nSample output:")
print(
    df[
        [
            "arrival_time",
            "departure_time",
            "arrival_hour",
            "departure_hour",
            "arrival_period",
            "departure_period",
        ]
    ].head(5).to_string(index=False)
)

print("\nMumbai time feature engineering completed!")