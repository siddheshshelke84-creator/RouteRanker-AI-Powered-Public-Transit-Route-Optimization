from pathlib import Path
import pandas as pd

base = Path("Data")

files_to_check = {
    "Mumbai time features": (
        base / "mumbai" / "stop_times_features.csv",
        [
            "arrival_hour",
            "departure_hour",
            "arrival_period",
            "departure_period"
        ]
    ),
    "Mumbai route activity": (
        base / "mumbai" / "route_hourly_activity.csv",
        ["route_id", "clock_hour", "scheduled_trip_count"]
    ),
    "Mumbai route profiles": (
        base / "mumbai" / "route_profiles.csv",
        ["route_id", "total_trips", "unique_stops"]
    ),
}

print("WEEK 2 OUTPUT VERIFICATION\n")

passed = 0
checked = 0

for name, (path, required_columns) in files_to_check.items():
    if not path.exists():
        print(f"[MISSING] {name}: {path}")
        continue

    try:
        df = pd.read_csv(path, nrows=5)

        missing_columns = [
            column
            for column in required_columns
            if column not in df.columns
        ]

        checked += 1

        if missing_columns:
            print(
                f"[CHECK] {name}: missing columns "
                f"{missing_columns}"
            )
        else:
            print(f"[OK] {name}: required columns found")
            passed += 1

    except Exception as error:
        print(f"[ERROR] {name}: {error}")

print("\nVerification finished.")
print(f"Passed: {passed}/{checked} existing files checked")