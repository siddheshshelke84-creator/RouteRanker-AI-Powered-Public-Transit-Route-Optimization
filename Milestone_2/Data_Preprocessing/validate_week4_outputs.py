import pandas as pd
from pathlib import Path

project_path = Path(__file__).resolve().parent.parent
output_path = project_path / "Data Preprocessing" / "Outputs"

required_files = {
    "minmax_scaled_features.csv": (1115, 3),
    "standard_scaled_features.csv": (1115, 3),
    "encoded_features.csv": (1609, 5),
    "clustering_dataset.csv": (1115, 6),
    "classification_dataset.csv": (1115, 3),
    "clustering_train.csv": (892, 6),
    "clustering_validation.csv": (223, 6),
    "classification_train.csv": (892, 3),
"classification_validation.csv": (223, 3)
}

all_passed = True

print("WEEK 4 FINAL VALIDATION")
print("=" * 45)

for filename, expected_shape in required_files.items():
    file_path = output_path / filename

    if not file_path.exists():
        print(f"[FAIL] {filename} - File not found")
        all_passed = False
        continue

    df = pd.read_csv(file_path)

    shape = df.shape
    missing = df.isnull().sum().sum()
    duplicates = df.duplicated().sum()

    if shape != expected_shape:
        print(f"[FAIL] {filename} - Shape: {shape}, Expected: {expected_shape}")
        all_passed = False
    elif missing > 0:
        print(f"[FAIL] {filename} - Missing values: {missing}")
        all_passed = False
    elif duplicates > 0:
        print(f"[FAIL] {filename} - Duplicate rows: {duplicates}")
        all_passed = False
    else:
        print(f"[PASS] {filename} - Shape: {shape}, Missing: 0, Duplicates: 0")

print("\n" + "=" * 45)

if all_passed:
    print("WEEK 4 FINAL VALIDATION: PASS")
else:
    print("WEEK 4 FINAL VALIDATION: FAIL")

print("Total Files Checked:", len(required_files))