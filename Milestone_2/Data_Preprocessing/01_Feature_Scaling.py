import pandas as pd
from pathlib import Path
from sklearn.preprocessing import MinMaxScaler, StandardScaler

project_path = Path(__file__).resolve().parent.parent
data_path = project_path / "Data" / "mumbai"
output_path = project_path / "Data Preprocessing" / "Outputs"

output_path.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(data_path / "route_profiles.csv")

print("Original Dataset Shape:", df.shape)
print("\nOriginal Dataset:")
print(df.head())

print("\nMissing Values:")
print(df.isnull().sum())

print("\nDuplicate Rows:", df.duplicated().sum())

features = ["total_trips", "unique_stops"]

if df[features].isnull().any().any():
    raise ValueError("Missing values found in numerical features.")

minmax_scaler = MinMaxScaler()
minmax_data = df.copy()
minmax_data[features] = minmax_scaler.fit_transform(df[features])

standard_scaler = StandardScaler()
standard_data = df.copy()
standard_data[features] = standard_scaler.fit_transform(df[features])

minmax_data.to_csv(output_path / "minmax_scaled_features.csv", index=False)
standard_data.to_csv(output_path / "standard_scaled_features.csv", index=False)

print("\nMinMax Scaled Dataset:")
print(minmax_data.head())

print("\nStandard Scaled Dataset:")
print(standard_data.head())

print("\nMinMax Range:")
print(minmax_data[features].min())
print(minmax_data[features].max())

print("\nStandard Scaler Mean:")
print(standard_data[features].mean().round(2))

print("\nStandard Scaler Standard Deviation:")
print(standard_data[features].std().round(2))

print("\nFeature Scaling Completed Successfully!")
print("Output Location:", output_path)