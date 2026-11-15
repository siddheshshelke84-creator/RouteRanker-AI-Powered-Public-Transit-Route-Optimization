import pandas as pd
from pathlib import Path

project_path = Path(__file__).resolve().parent.parent
data_path = project_path / "Data" / "mumbai"
output_path = project_path / "Data Preprocessing" / "Outputs"

output_path.mkdir(parents=True, exist_ok=True)

routes = pd.read_csv(data_path / "routes.txt", dtype=str)

print("Original Dataset Shape:", routes.shape)
print("\nOriginal Dataset:")
print(routes.head())

print("\nMissing Values:")
print(routes.isnull().sum())

print("\nAgency Distribution:")
print(routes["agency_id"].value_counts())

encoded_routes = pd.get_dummies(
    routes[["route_id", "agency_id"]],
    columns=["agency_id"],
    prefix="agency",
    dtype=int
)

encoded_routes.to_csv(
    output_path / "encoded_features.csv",
    index=False
)

print("\nEncoded Dataset:")
print(encoded_routes.head())

print("\nEncoded Dataset Shape:", encoded_routes.shape)
print("\nEncoded Columns:")
print(encoded_routes.columns.tolist())

print("\nCategorical Encoding Completed Successfully!")
print("Output Location:", output_path)