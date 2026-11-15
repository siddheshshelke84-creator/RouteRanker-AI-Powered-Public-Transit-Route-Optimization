
import pandas as pd
from pathlib import Path

folder = Path("Data") / "mumbai"

print("\n========== WEEK 3 FINAL VALIDATION ==========")

all_passed = True

csv_files = [
    "route_hourly_activity.csv",
    "hourly_activity_summary.csv",
    "route_overlap_candidates.csv",
    "route_overlap_sequence_audit.csv",
    "route_metadata_verification.csv",
    "routes_without_trips.csv",
    "routes_without_trips_by_agency.csv",
    "route_profiles.csv",
    "route_activity_classification.csv",
    "low_activity_route_candidates.csv",
    "time_anomaly_records.csv",
    "overnight_scheduled_records.csv",
    "time_anomaly_summary.csv"
]

image_files = [
    "hourly_activity_line_chart.png",
    "route_hourly_heatmap.png"
]

html_files = [
    "route_density_heatmap.html"
]

print("\nCSV FILE VALIDATION")

for filename in csv_files:
    path = folder / filename

    if not path.exists():
        print(f"[MISSING] {filename}")
        all_passed = False
        continue

    try:
        df = pd.read_csv(path)

        if filename == "time_anomaly_records.csv":
            if len(df) == 0:
                print(f"[PASS] {filename} - Zero anomalies found")
            else:
                print(f"[CHECK] {filename} - {len(df)} anomaly records")
                all_passed = False
        elif df.empty:
            print(f"[EMPTY] {filename}")
            all_passed = False
        else:
            duplicates = int(df.duplicated().sum())
            missing = int(df.isna().sum().sum())

            print(
                f"[PASS] {filename} | Rows: {len(df)} | "
                f"Columns: {len(df.columns)} | "
                f"Missing: {missing} | Duplicates: {duplicates}"
            )

            if duplicates > 0 or missing > 0:
                all_passed = False

    except Exception as error:
        print(f"[ERROR] {filename}: {error}")
        all_passed = False

print("\nIMAGE FILE VALIDATION")

for filename in image_files:
    path = folder / filename

    if path.exists() and path.stat().st_size > 0:
        print(f"[PASS] {filename}")
    else:
        print(f"[MISSING OR EMPTY] {filename}")
        all_passed = False

print("\nHTML MAP VALIDATION")

for filename in html_files:
    path = folder / filename

    if path.exists() and path.stat().st_size > 0:
        print(f"[PASS] {filename}")
    else:
        print(f"[MISSING OR EMPTY] {filename}")
        all_passed = False

print("\nROUTE OVERLAP VALIDATION")

overlap_path = folder / "route_overlap_candidates.csv"
audit_path = folder / "route_overlap_sequence_audit.csv"

if overlap_path.exists() and audit_path.exists():
    overlaps = pd.read_csv(overlap_path)
    audit = pd.read_csv(audit_path)

    print("Total overlap candidates:", len(overlaps))
    print("Pairs investigated:", len(audit))

    if len(overlaps) != len(audit):
        all_passed = False
        print("[FAIL] Not all overlap candidates investigated")
    else:
        print("[PASS] All overlap candidates investigated")

else:
    all_passed = False
    print("[FAIL] Route overlap files missing")

print("\nTIME ANOMALY VALIDATION")

anomaly_path = folder / "time_anomaly_records.csv"
overnight_path = folder / "overnight_scheduled_records.csv"

if anomaly_path.exists() and overnight_path.exists():
    anomalies = pd.read_csv(anomaly_path)
    overnight = pd.read_csv(overnight_path)

    print("Anomaly records:", len(anomalies))
    print("Overnight records:", len(overnight))

    if len(anomalies) == 0:
        print("[PASS] No invalid time anomalies found")
    else:
        print("[FAIL] Anomaly records require investigation")
        all_passed = False

    if len(overnight) > 0:
        print("[PASS] Overnight records preserved")
    else:
        print("[CHECK] No overnight records found")

else:
    all_passed = False
    print("[FAIL] Time anomaly output files missing")

print("\nROUTE-HOUR DATA VALIDATION")

route_hour_path = folder / "route_hourly_activity.csv"

if route_hour_path.exists():
    df = pd.read_csv(route_hour_path)

    required = {
        "route_id",
        "clock_hour",
        "scheduled_trip_count"
    }

    if required.issubset(df.columns):
        invalid_hours = int(
            (~df["clock_hour"].between(0, 23)).sum()
        )

        duplicate_pairs = int(
            df.duplicated(
                subset=["route_id", "clock_hour"]
            ).sum()
        )

        missing_required = int(
            df[
                ["route_id", "clock_hour", "scheduled_trip_count"]
            ].isna().sum().sum()
        )

        print("Total rows:", len(df))
        print("Invalid hours:", invalid_hours)
        print("Duplicate route-hour pairs:", duplicate_pairs)
        print("Missing required values:", missing_required)

        if invalid_hours > 0 or duplicate_pairs > 0 or missing_required > 0:
            all_passed = False
        else:
            print("[PASS] Route-hour data verified")

    else:
        all_passed = False
        print("[FAIL] Required route-hour columns missing")

else:
    all_passed = False
    print("[FAIL] Route-hour file missing")

print("\n========== FINAL RESULT ==========")

if all_passed:
    print("WEEK 3 FINAL VALIDATION: PASS")
else:
    print("WEEK 3 FINAL VALIDATION: CHECK REQUIRED")
