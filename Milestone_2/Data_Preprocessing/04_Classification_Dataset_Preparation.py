import pandas as pd
from pathlib import Path

project_path = Path(__file__).resolve().parent.parent
data_path = project_path / "Data" / "mumbai"
output_path = project_path / "Data Preprocessing" / "Outputs"

output_path.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(data_path / "route_activity_classification.csv")

print("Original Dataset Shape:", df.shape)

print("\nOriginal Dataset:")
print(df.head())

print("\nMissing Values:")
print(df.isnull().sum())

print("\nActivity Level Distribution:")
print(df["activity_level"].value_counts())

features = ["unique_stops"]
target = "activity_level"

classification_data = df[["route_id"] + features + [target]].copy()

print("\nClassification Dataset:")
print(classification_data.head())

print("\nClassification Dataset Shape:", classification_data.shape)

print("\nFeature Columns:", features)
print("Target Column:", target)

print("\nMissing Values in Prepared Dataset:")
print(classification_data.isnull().sum())

print("\nDuplicate Rows:", classification_data.duplicated().sum())

if classification_data[features + [target]].isnull().any().any():
    raise ValueError("Missing values found in classification dataset.")

classification_data.to_csv(
    output_path / "classification_dataset.csv",
    index=False
)

print("\nClassification Dataset Preparation Completed Successfully!")
print("Output Location:", output_path)