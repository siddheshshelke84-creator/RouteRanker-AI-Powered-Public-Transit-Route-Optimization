from pathlib import Path
import pandas as pd

files = [
    "routes.txt",
    "trips.txt",
    "stop_times.txt",
    "stops.txt",
    "calendar.txt"
]

folder = Path("Data") / "mumbai"
cleaned_folder = folder / "cleaned"

print("\n========== MUMBAI ==========")

for filename in files:
    original_path = folder / filename
    cleaned_path = cleaned_folder / filename

    if not original_path.exists() or not cleaned_path.exists():
        print(f"\nFILE NOT FOUND: {filename}")
        continue

    original = pd.read_csv(
        original_path,
        dtype=str,
        low_memory=False
    )

    cleaned = pd.read_csv(
        cleaned_path,
        dtype=str,
        low_memory=False
    )

    rows_match = len(original) == len(cleaned)

    print(
        f"{filename}: "
        f"original rows={len(original)}, "
        f"cleaned rows={len(cleaned)}, "
        f"row counts match={rows_match}"
    )

print("\nMumbai cleaned data verification completed!")