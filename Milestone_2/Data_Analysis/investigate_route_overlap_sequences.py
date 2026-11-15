
import pandas as pd
from pathlib import Path

def load_trip_sequences(folder):
    trips = pd.read_csv(
        folder / "trips.txt",
        dtype=str,
        usecols=["trip_id", "route_id"]
    )

    stop_times = pd.read_csv(
        folder / "stop_times.txt",
        dtype=str,
        usecols=["trip_id", "stop_id", "stop_sequence"]
    )

    stop_times["stop_sequence"] = pd.to_numeric(
        stop_times["stop_sequence"],
        errors="coerce"
    )

    stop_times = stop_times.dropna(
        subset=["trip_id", "stop_id", "stop_sequence"]
    )

    stop_times = stop_times.sort_values(
        ["trip_id", "stop_sequence"]
    )

    trip_sequences = (
        stop_times.groupby("trip_id")["stop_id"]
        .apply(tuple)
        .to_dict()
    )

    trips = trips.drop_duplicates(subset=["trip_id"])

    trips["stop_sequence_tuple"] = trips["trip_id"].map(
        trip_sequences
    )

    trips = trips.dropna(subset=["stop_sequence_tuple"])

    route_sequences = {}

    for route_id, group in trips.groupby("route_id"):
        route_sequences[route_id] = set(
            group["stop_sequence_tuple"]
        )

    route_patterns = {
        route_id: patterns
        for route_id, patterns in route_sequences.items()
    }

    reversed_patterns = {
        route_id: {
            tuple(reversed(sequence))
            for sequence in patterns
        }
        for route_id, patterns in route_patterns.items()
    }

    route_stop_sets = {
        route_id: {
            stop_id
            for sequence in patterns
            for stop_id in sequence
        }
        for route_id, patterns in route_patterns.items()
    }

    return route_patterns, reversed_patterns, route_stop_sets


folder = Path("Data") / "mumbai"

overlap_file = folder / "route_overlap_candidates.csv"

if not overlap_file.exists():
    print("Mumbai overlap file not found.")

else:
    overlaps = pd.read_csv(
        overlap_file,
        dtype={"route_a": str, "route_b": str}
    )

    if overlaps.empty:
        print("No overlap candidates found.")

    else:
        route_patterns, reversed_patterns, route_stop_sets = (
            load_trip_sequences(folder)
        )

        results = []

        for _, pair in overlaps.iterrows():
            route_a = pair["route_a"]
            route_b = pair["route_b"]

            patterns_a = route_patterns.get(route_a, set())
            patterns_b = route_patterns.get(route_b, set())

            exact_matches = patterns_a & patterns_b

            reverse_matches = (
                reversed_patterns.get(route_a, set())
                & patterns_b
            )

            stops_a = route_stop_sets.get(route_a, set())
            stops_b = route_stop_sets.get(route_b, set())

            results.append({
                "route_a": route_a,
                "route_b": route_b,
                "jaccard_similarity": pair["jaccard_similarity"],
                "shared_stop_count": pair["shared_stop_count"],
                "route_a_trip_count": len(patterns_a),
                "route_b_trip_count": len(patterns_b),
                "route_a_unique_patterns": len(patterns_a),
                "route_b_unique_patterns": len(patterns_b),
                "same_stop_set": stops_a == stops_b,
                "exact_sequence_pattern_matches": len(exact_matches),
                "reverse_sequence_pattern_matches": len(reverse_matches)
            })

        output = pd.DataFrame(results)

        output = output.sort_values(
            ["exact_sequence_pattern_matches",
             "reverse_sequence_pattern_matches",
             "shared_stop_count"],
            ascending=False
        )

        output_path = folder / "route_overlap_sequence_audit.csv"

        output.to_csv(output_path, index=False)

        print("\n========== MUMBAI ROUTE OVERLAP AUDIT ==========")
        print("Total candidates:", len(overlaps))
        print("Pairs investigated:", len(output))
        print("Same stop set:", output["same_stop_set"].sum())
        print(
            "Exact sequence matches:",
            (output["exact_sequence_pattern_matches"] > 0).sum()
        )
        print(
            "Reverse sequence matches:",
            (output["reverse_sequence_pattern_matches"] > 0).sum()
        )
        print("Saved:", output_path)
        print("\nTop 10 Results:")
        print(output.head(10).to_string(index=False))

        print("\nMumbai sequence investigation completed.")
