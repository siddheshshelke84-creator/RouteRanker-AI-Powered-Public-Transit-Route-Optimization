
from pathlib import Path
import pandas as pd
import numpy as np
import joblib

from sklearn.preprocessing import StandardScaler
from sklearn.cluster import DBSCAN
from sklearn.metrics import pairwise_distances, silhouette_score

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

dbscan_model = DBSCAN(
    eps=0.9,
    min_samples=5
)

train_labels = dbscan_model.fit_predict(X_train_scaled)

core_points = dbscan_model.components_
core_labels = train_labels[dbscan_model.core_sample_indices_]

validation_distances = pairwise_distances(
    X_validation_scaled,
    core_points,
    metric="euclidean"
)

validation_labels = np.full(len(validation_data), -1, dtype=int)

if len(core_points) > 0:
    nearest_core_indices = validation_distances.argmin(axis=1)
    nearest_distances = validation_distances[
        np.arange(len(validation_data)),
        nearest_core_indices
    ]

    valid_assignments = nearest_distances <= dbscan_model.eps

    validation_labels[valid_assignments] = core_labels[
        nearest_core_indices[valid_assignments]
    ]

results = validation_data[["route_id"] + features].copy()
results["dbscan_cluster"] = validation_labels

results["assignment_status"] = np.where(
    validation_labels == -1,
    "Noise",
    "Assigned"
)

results.to_csv(
    output_folder / "dbscan_inference_results.csv",
    index=False
)

joblib.dump(
    dbscan_model,
    output_folder / "dbscan_train_only_model.joblib"
)

joblib.dump(
    scaler,
    output_folder / "dbscan_train_only_scaler.joblib"
)

cluster_count = len(set(train_labels) - {-1})
noise_count = int(np.sum(train_labels == -1))

print("DBSCAN INFERENCE COMPLETED")

print("\nTraining Routes:", len(train_data))
print("Validation Routes:", len(validation_data))

print("\nTraining Clusters:", cluster_count)
print("Training Noise Points:", noise_count)

print("\nValidation Assignment Distribution:")
print(results["dbscan_cluster"].value_counts().sort_index())

print("\nValidation Assignment Status:")
print(results["assignment_status"].value_counts())

if cluster_count >= 2:
    non_noise_mask = train_labels != -1
    if len(set(train_labels[non_noise_mask])) >= 2:
        score = silhouette_score(
            X_train_scaled[non_noise_mask],
            train_labels[non_noise_mask]
        )
        print("\nTraining Silhouette Score:", round(score, 4))
    else:
        print("\nTraining Silhouette Score: Not available")
else:
    print("\nTraining Silhouette Score: Not available")

print("\nSample Validation Results:")
print(results.head(10).to_string(index=False))

print("\nDBSCAN model and scaler saved successfully!")
print("\nDBSCAN INFERENCE: PASS")
