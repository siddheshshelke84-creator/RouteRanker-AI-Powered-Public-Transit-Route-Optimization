
import pandas as pd
import re
from pathlib import Path

folder = Path("Data") / "mumbai"

input_file = folder / "stop_times.txt"

print("\n========== MUMBAI TIME ANOMALY INVESTIGATION ==========")

df = pd.read_csv(
    input_file,
    dtype=str,
    low_memory=False
)

required_columns = [
    "trip_id",
    "stop_id",
    "stop_sequence",
    "arrival_time",
    "departure_time"
]

missing_columns = [
    col for col in required_columns
    if col not in df.columns
]

if missing_columns:
    raise ValueError(f"Missing columns: {missing_columns}")

def parse_gtfs_time(value):
    if pd.isna(value):
        return None

    value = str(value).strip()

    if not re.fullmatch(r"\d{1,3}:\d{2}:\d{2}", value):
        return None

    hour, minute, second = map(int, value.split(":"))

    if minute > 59 or second > 59:
        return None

    return hour * 3600 + minute * 60 + second

for col in ["arrival_time", "departure_time"]:
    df[col + "_seconds"] = df[col].apply(parse_gtfs_time)

df["stop_sequence_numeric"] = pd.to_numeric(
    df["stop_sequence"],
    errors="coerce"
)

invalid_format = (
    df["arrival_time_seconds"].isna()
    | df["departure_time_seconds"].isna()
    | df["stop_sequence_numeric"].isna()
)

negative_time = (
    df["arrival_time_seconds"].lt(0)
    | df["departure_time_seconds"].lt(0)
)

same_stop_time_issue = (
    df["departure_time_seconds"]
    < df["arrival_time_seconds"]
)

df = df.sort_values(
    ["trip_id", "stop_sequence_numeric"]
).copy()

df["previous_departure_seconds"] = (
    df.groupby("trip_id")["departure_time_seconds"].shift(1)
)

sequence_time_issue = (
    df["arrival_time_seconds"].notna()
    & df["previous_departure_seconds"].notna()
    & (
        df["arrival_time_seconds"]
        < df["previous_departure_seconds"]
    )
)

overnight_time = (
    df["arrival_time_seconds"].ge(86400)
    | df["departure_time_seconds"].ge(86400)
)

df["anomaly_type"] = ""

df.loc[
    invalid_format,
    "anomaly_type"
] += "Invalid or Missing Time/Sequence; "

df.loc[
    negative_time,
    "anomaly_type"
] += "Negative Time; "

df.loc[
    same_stop_time_issue,
    "anomaly_type"
] += "Departure Before Arrival; "

df.loc[
    sequence_time_issue,
    "anomaly_type"
] += "Time Decreases Across Stops; "

anomalies = df[
    df["anomaly_type"] != ""
].copy()

overnight = df[
    overnight_time
].drop(
    columns=["anomaly_type"]
).copy()

summary = pd.DataFrame({
    "check": [
        "Total Records",
        "Invalid or Missing Time/Sequence",
        "Negative Time",
        "Departure Before Arrival",
        "Time Decreases Across Stops",
        "Overnight Scheduled Records",
        "Final Anomaly Records"
    ],
    "count": [
        len(df),
        int(invalid_format.sum()),
        int(negative_time.sum()),
        int(same_stop_time_issue.sum()),
        int(sequence_time_issue.sum()),
        len(overnight),
        len(anomalies)
    ]
})

anomaly_file = folder / "time_anomaly_records.csv"
overnight_file = folder / "overnight_scheduled_records.csv"
summary_file = folder / "time_anomaly_summary.csv"

anomalies.to_csv(anomaly_file, index=False)
overnight.to_csv(overnight_file, index=False)
summary.to_csv(summary_file, index=False)

print("Total Records:", len(df))
print("Invalid or Missing Time/Sequence:", int(invalid_format.sum()))
print("Negative Time:", int(negative_time.sum()))
print("Departure Before Arrival:", int(same_stop_time_issue.sum()))
print("Time Decreases Across Stops:", int(sequence_time_issue.sum()))
print("Overnight Scheduled Records:", len(overnight))
print("Final Anomaly Records:", len(anomalies))

print("\nSaved Outputs:")
print(anomaly_file)
print(overnight_file)
print(summary_file)

print("\nMumbai Time Anomaly Investigation Completed!")
