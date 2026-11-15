
from pathlib import Path
import pandas as pd
import joblib

project_folder = Path(r"D:\RouteRanker")

model_folder = project_folder / "Model_Development" / "Outputs"
data_folder = project_folder / "Data Preprocessing" / "Outputs"

output_folder = (
    project_folder
    / "Model_Development"
    / "Inference_Optimization"
    / "Outputs"
)

output_folder.mkdir(parents=True, exist_ok=True)

print("LOADING CLASSIFICATION MODELS")

rf_model = joblib.load(
    model_folder / "random_forest_model.joblib"
)

xgb_model = joblib.load(
    model_folder / "xgboost_model.joblib"
)

label_encoder = joblib.load(
    model_folder / "label_encoder.joblib"
)

print("Random Forest loaded successfully")
print("XGBoost loaded successfully")
print("Label Encoder loaded successfully")

print("\nLOADING DATASETS")

clustering_validation = pd.read_csv(
    data_folder / "clustering_validation.csv"
)

classification_train = pd.read_csv(
    data_folder / "classification_train.csv"
)

print("Clustering validation shape:", clustering_validation.shape)
print("Classification training shape:", classification_train.shape)

if clustering_validation["route_id"].duplicated().any():
    raise ValueError("Duplicate route IDs found in clustering validation.")

if clustering_validation["unique_stops"].isna().any():
    raise ValueError("Missing unique_stops values found.")

X_inference = clustering_validation[["unique_stops"]]

print("\nRUNNING RANDOM FOREST INFERENCE")

rf_predictions = rf_model.predict(X_inference)
rf_probabilities = rf_model.predict_proba(X_inference)

print("Random Forest predictions completed")

print("\nRUNNING XGBOOST INFERENCE")

xgb_predictions = xgb_model.predict(X_inference)
xgb_probabilities = xgb_model.predict_proba(X_inference)

print("XGBoost predictions completed")

results = clustering_validation[
    ["route_id", "unique_stops"]
].copy()

results["rf_predicted_activity"] = (
    label_encoder.inverse_transform(rf_predictions)
)

results["rf_confidence"] = (
    rf_probabilities.max(axis=1).round(4)
)

results["xgb_predicted_activity"] = (
    label_encoder.inverse_transform(xgb_predictions)
)

results["xgb_confidence"] = (
    xgb_probabilities.max(axis=1).round(4)
)

training_route_ids = set(classification_train["route_id"])

results["classification_training_overlap"] = (
    results["route_id"].isin(training_route_ids)
)

overlap_count = int(
    results["classification_training_overlap"].sum()
)

unseen_count = len(results) - overlap_count

output_file = (
    output_folder
    / "classification_matching_results.csv"
)

results.to_csv(output_file, index=False)

print("\nCLASSIFICATION MATCHING SUMMARY")

print("Total routes:", len(results))
print("Random Forest predictions:", results["rf_predicted_activity"].notna().sum())
print("XGBoost predictions:", results["xgb_predicted_activity"].notna().sum())

print("\nTraining Data Overlap Audit")
print("Routes also present in classification training:", overlap_count)
print("Routes not present in classification training:", unseen_count)

print("\nRandom Forest Prediction Distribution")
print(results["rf_predicted_activity"].value_counts())

print("\nXGBoost Prediction Distribution")
print(results["xgb_predicted_activity"].value_counts())

print("\nSAMPLE PREDICTIONS")

print(results.head(10).to_string(index=False))

print("\nSaved file:", output_file)

if len(results) == 223 and results["rf_predicted_activity"].notna().all() and results["xgb_predicted_activity"].notna().all():
    print("\nCLASSIFICATION MATCHING: PASS")
else:
    print("\nCLASSIFICATION MATCHING: FAILED")
