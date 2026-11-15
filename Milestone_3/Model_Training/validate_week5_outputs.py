from pathlib import Path
import pandas as pd
import joblib

output_folder = Path(r"D:\RouteRanker\Model_Development\Outputs")

required_files = [
    "clustering_results.csv",
    "clustering_model_comparison.csv",
    "kmeans_model.joblib",
    "dbscan_model.joblib",
    "clustering_scaler.joblib",
    "classification_model_comparison.csv",
    "random_forest_model.joblib",
    "xgboost_model.joblib",
    "label_encoder.joblib"
]

print("WEEK 5 FINAL VALIDATION")
print("-" * 45)

all_passed = True

for file_name in required_files:
    file_path = output_folder / file_name

    if file_path.exists() and file_path.stat().st_size > 0:
        print(f"PASS: {file_name}")
    else:
        print(f"FAIL: {file_name}")
        all_passed = False

print("\nChecking CSV files...")

csv_files = [
    "clustering_results.csv",
    "clustering_model_comparison.csv",
    "classification_model_comparison.csv"
]

for file_name in csv_files:
    file_path = output_folder / file_name

    if file_path.exists():
        data = pd.read_csv(file_path)

        if not data.empty and data.isnull().sum().sum() == 0:
            print(f"PASS: {file_name} | Shape: {data.shape}")
        else:
            print(f"FAIL: {file_name} | Empty or missing values found")
            all_passed = False

print("\nChecking saved models...")

model_files = [
    "kmeans_model.joblib",
    "dbscan_model.joblib",
    "clustering_scaler.joblib",
    "random_forest_model.joblib",
    "xgboost_model.joblib",
    "label_encoder.joblib"
]

for file_name in model_files:
    try:
        joblib.load(output_folder / file_name)
        print(f"PASS: {file_name} loaded successfully")
    except Exception as error:
        print(f"FAIL: {file_name} | {error}")
        all_passed = False

print("\n" + "-" * 45)

if all_passed:
    print("WEEK 5 FINAL VALIDATION: PASS")
else:
    print("WEEK 5 FINAL VALIDATION: FAILED")