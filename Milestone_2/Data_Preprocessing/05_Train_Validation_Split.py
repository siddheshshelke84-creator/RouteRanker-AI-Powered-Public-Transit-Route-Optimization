import pandas as pd
from pathlib import Path
from sklearn.model_selection import train_test_split

project_path = Path(__file__).resolve().parent.parent
output_path = project_path / "Data Preprocessing" / "Outputs"

clustering_data = pd.read_csv(output_path / "clustering_dataset.csv")
classification_data = pd.read_csv(output_path / "classification_dataset.csv")

clustering_train, clustering_validation = train_test_split(
    clustering_data,
    test_size=0.2,
    random_state=42
)

classification_train, classification_validation = train_test_split(
    classification_data,
    test_size=0.2,
    random_state=42,
    stratify=classification_data["activity_level"]
)

clustering_train.to_csv(output_path / "clustering_train.csv", index=False)
clustering_validation.to_csv(output_path / "clustering_validation.csv", index=False)

classification_train.to_csv(output_path / "classification_train.csv", index=False)
classification_validation.to_csv(output_path / "classification_validation.csv", index=False)

print("Clustering Training Shape:", clustering_train.shape)
print("Clustering Validation Shape:", clustering_validation.shape)

print("Classification Training Shape:", classification_train.shape)
print("Classification Validation Shape:", classification_validation.shape)

print("\nClassification Training Distribution:")
print(classification_train["activity_level"].value_counts())

print("\nClassification Validation Distribution:")
print(classification_validation["activity_level"].value_counts())

print("\nTrain-Validation Split Completed Successfully!")