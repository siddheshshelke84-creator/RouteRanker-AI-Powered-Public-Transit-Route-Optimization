
from pathlib import Path
import pandas as pd
import joblib

from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

project_folder = Path(r"D:\RouteRanker")

data_folder = project_folder / "Data Preprocessing" / "Outputs"
output_folder = project_folder / "Model_Development" / "Inference_Optimization" / "Outputs"

output_folder.mkdir(parents=True, exist_ok=True)

train_data = pd.read_csv(data_folder / "clustering_train.csv")
validation_data = pd.read_csv(data_folder / "clustering_validation.csv")

features = [
    "total_trips",
    "unique_stops",
    "average_hourly_trips",
    "peak_hour",
    "active_hours"
]

X_train = train_data[features]
X_validation = validation_data[features]

scaler = StandardScaler()

X_train_scaled = scaler.fit_transform(X_train)
X_validation_scaled = scaler.transform(X_validation)

kmeans_model = KMeans(
    n_clusters=5,
    random_state=42,
    n_init=10
)

train_labels = kmeans_model.fit_predict(X_train_scaled)
validation_labels = kmeans_model.predict(X_validation_scaled)

results = validation_data[["route_id"] + features].copy()
results["kmeans_cluster"] = validation_labels

results.to_csv(
    output_folder / "kmeans_inference_results.csv",
    index=False
)

joblib.dump(
    kmeans_model,
    output_folder / "kmeans_train_only_model.joblib"
)

joblib.dump(
    scaler,
    output_folder / "kmeans_train_only_scaler.joblib"
)

print("K-MEANS INFERENCE COMPLETED")
print("Training routes:", len(train_data))
print("Validation routes:", len(validation_data))
print("Clusters:", len(set(validation_labels)))

print("\nValidation Cluster Distribution:")
print(results["kmeans_cluster"].value_counts().sort_index())

print("\nTraining Silhouette Score:",
      round(silhouette_score(X_train_scaled, train_labels), 4))

print("\nSample Validation Results:")
print(results.head(10).to_string(index=False))

print("\nK-Means inference results saved successfully!")
print("\nCLUSTERING INFERENCE: PASS")
