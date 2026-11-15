
from pathlib import Path
import pandas as pd
import joblib

project_folder = Path(r"D:\RouteRanker")

model_folder = project_folder / "Model_Development" / "Outputs"
data_folder = project_folder / "Data Preprocessing" / "Outputs"
output_folder = project_folder / "Model_Development" / "Inference_Optimization" / "Outputs"

output_folder.mkdir(parents=True, exist_ok=True)

rf_model = joblib.load(model_folder / "random_forest_model.joblib")
xgb_model = joblib.load(model_folder / "xgboost_model.joblib")
label_encoder = joblib.load(model_folder / "label_encoder.joblib")

classification_train = pd.read_csv(data_folder / "classification_train.csv")
classification_validation = pd.read_csv(data_folder / "classification_validation.csv")

clustering_train = pd.read_csv(data_folder / "clustering_train.csv")
clustering_validation = pd.read_csv(data_folder / "clustering_validation.csv")

print("MODELS LOADED SUCCESSFULLY")
print("Random Forest:", type(rf_model).__name__)
print("XGBoost:", type(xgb_model).__name__)

print("\nDATASETS LOADED SUCCESSFULLY")
print("Classification Train:", classification_train.shape)
print("Classification Validation:", classification_validation.shape)
print("Clustering Train:", clustering_train.shape)
print("Clustering Validation:", clustering_validation.shape)

print("\nClassification Classes:", label_encoder.classes_)
print("\nWEEK 6 DATA LOADING: PASS")


X_validation = classification_validation[["unique_stops"]]

rf_predictions = rf_model.predict(X_validation)
xgb_predictions = xgb_model.predict(X_validation)

rf_probabilities = rf_model.predict_proba(X_validation)
xgb_probabilities = xgb_model.predict_proba(X_validation)

inference_results = classification_validation[
    ["route_id", "unique_stops", "activity_level"]
].copy()

inference_results["rf_predicted_activity"] = label_encoder.inverse_transform(
    rf_predictions
)

inference_results["rf_confidence"] = rf_probabilities.max(axis=1).round(4)

inference_results["xgb_predicted_activity"] = label_encoder.inverse_transform(
    xgb_predictions
)

inference_results["xgb_confidence"] = xgb_probabilities.max(axis=1).round(4)

inference_file = output_folder / "classification_inference_results.csv"

inference_results.to_csv(inference_file, index=False)

print("\nCLASSIFICATION INFERENCE COMPLETED")
print("Total routes processed:", len(inference_results))

print("\nRandom Forest Predictions:")
print(inference_results["rf_predicted_activity"].value_counts())

print("\nXGBoost Predictions:")
print(inference_results["xgb_predicted_activity"].value_counts())

print("\nSample Predictions:")
print(inference_results.head(10).to_string(index=False))

print("\nSaved:", inference_file)
print("\nCLASSIFICATION INFERENCE: PASS")

