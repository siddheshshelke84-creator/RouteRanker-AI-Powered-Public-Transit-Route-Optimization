from pathlib import Path
import pandas as pd

print("\n========== MUMBAI ==========")

file_path = Path("Data") / "mumbai" / "stop_times.txt"
df = pd.read_csv(file_path, low_memory=False)

for column in ["arrival_time", "departure_time"]:
    times = df[column].dropna().astype(str)

    valid_format = times.str.match(
        r"^\d{1,3}:[0-5]\d:[0-5]\d$"
    )

    invalid_count = (~valid_format).sum()

    print(f"\nColumn: {column}")
    print(f"Total non-missing values: {len(times)}")
    print(f"Invalid format values: {invalid_count}")

    if invalid_count > 0:
        print("Examples of invalid values:")
        print(times[~valid_format].head(5).to_list())

print("\nMumbai time format validation completed!")