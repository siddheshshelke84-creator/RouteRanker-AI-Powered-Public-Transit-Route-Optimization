
import os
import pandas as pd
import folium
from folium.plugins import HeatMap
from pathlib import Path

project_path = Path(__file__).resolve().parent.parent
data_path = project_path / "Data" / "mumbai"
output_path = data_path / "route_density_heatmap.html"

api_key = os.environ.get("MAPTILER_API_KEY")

if not api_key:
    raise ValueError("MapTiler API key not found. Set MAPTILER_API_KEY first.")

print("Loading Mumbai GTFS datasets...")

stops = pd.read_csv(data_path / "stops.txt")
stop_times = pd.read_csv(data_path / "stop_times.txt")
trips = pd.read_csv(data_path / "trips.txt")

print("Stops:", stops.shape)
print("Stop Times:", stop_times.shape)
print("Trips:", trips.shape)

stop_route_data = stop_times.merge(
    trips[["trip_id", "route_id"]],
    on="trip_id",
    how="inner"
)

stop_route_counts = (
    stop_route_data.groupby("stop_id")["route_id"]
    .nunique()
    .reset_index()
)

stop_route_counts.columns = ["stop_id", "route_count"]

map_data = stops.merge(
    stop_route_counts,
    on="stop_id",
    how="inner"
)

map_data["stop_lat"] = pd.to_numeric(
    map_data["stop_lat"], errors="coerce"
)

map_data["stop_lon"] = pd.to_numeric(
    map_data["stop_lon"], errors="coerce"
)

map_data = map_data.dropna(
    subset=["stop_lat", "stop_lon", "route_count"]
)

map_data = map_data[
    map_data["stop_lat"].between(-90, 90)
    & map_data["stop_lon"].between(-180, 180)
]

if map_data.empty:
    raise ValueError("No valid geographic stop data found.")

print("\nGeographic Stop Records:", len(map_data))

print("\nTop 10 Stops by Route Density:")
print(
    map_data.nlargest(10, "route_count")[
        ["stop_name", "route_count"]
    ].to_string(index=False)
)

center_lat = map_data["stop_lat"].mean()
center_lon = map_data["stop_lon"].mean()

mumbai_map = folium.Map(
    location=[center_lat, center_lon],
    zoom_start=11,
    tiles=None
)

folium.TileLayer(
    tiles=f"https://api.maptiler.com/maps/streets-v2/{{z}}/{{x}}/{{y}}.png?key={api_key}",
    attr="MapTiler",
    name="MapTiler Streets",
    overlay=False,
    control=True
).add_to(mumbai_map)

heat_data = map_data[
    ["stop_lat", "stop_lon", "route_count"]
].values.tolist()

HeatMap(
    heat_data,
    radius=18,
    blur=15,
    min_opacity=0.4,
    name="Route Density"
).add_to(mumbai_map)

folium.LayerControl().add_to(mumbai_map)

mumbai_map.save(output_path)

print("\nGeographic Route Density Heatmap Created Successfully!")
print("Output File:", output_path)
print("Total Stops Mapped:", len(map_data))
