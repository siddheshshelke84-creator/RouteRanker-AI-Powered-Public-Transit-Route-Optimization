from pathlib import Path
import pandas as pd

folder = Path("Data") / "mumbai"
routes_file = folder / "routes.txt"

routes = pd.read_csv(
    routes_file,
    dtype=str,
    low_memory=False
)

selected_routes = [
    "TMT_126_0",
    "TMT_126_1",
    "KDMT_5507",
    "KDMT_5508",
    "BEST_1912",
    "BEST_3828",
    "BEST_1734",
    "BEST_3964",
    "BEST_1735",
    "BEST_3963",
    "BEST_4044",
    "BEST_4045",
    "BEST_4046",
    "BEST_4200",
    "BEST_4047",
    "BEST_4201",
    "BEST_4117",
    "BEST_4118"
]

metadata = routes[
    routes["route_id"].isin(selected_routes)
].copy()

print("\nMUMBAI ROUTE METADATA")
print(metadata.to_string(index=False))

output_path = folder / "route_metadata_verification.csv"
metadata.to_csv(output_path, index=False)

print("\nTotal routes found:", len(metadata))
print("Saved:", output_path)