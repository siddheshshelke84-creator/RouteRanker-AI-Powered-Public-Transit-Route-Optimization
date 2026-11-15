
from pathlib import Path
import pandas as pd

project_folder = Path(r"D:\RouteRanker")

output_folder = (
    project_folder
    / "Model_Development"
    / "Inference_Optimization"
    / "Outputs"
)

print("=" * 65)
print("ROUTERANKER - WEEK 6 FINAL VALIDATION")
print("=" * 65)

required_files = {
    "classification_inference_results.csv": 223,
    "classification_matching_results.csv": 223,
    "kmeans_inference_results.csv": 223,
    "dbscan_inference_results.csv": 223,
    "route_efficiency_analysis.csv": 223,
    "inefficient_route_candidates.csv": 51,
    "route_structure_audit.csv": 51,
    "route_stop_patterns.csv": 808,
    "route_overlap_analysis.csv": 2,
    "all_route_pair_similarities.csv": 1275,
    "route_merge_validation.csv": 2,
    "trip_sequence_inspection.csv": 9,
    "route_frequency_by_period.csv": 157,
    "route_frequency_summary.csv": 51,
    "route_headway_summary.csv": 51,
    "large_departure_gaps.csv": 176,
    "trip_frequency_recommendations.csv": 51,
    "routes_requiring_frequency_review.csv": 31,
    "route_optimization_impact.csv": 51,
    "optimization_impact_summary.csv": 4
}

validation_results = []

print("\nSTEP 1: CHECKING REQUIRED OUTPUT FILES")

datasets = {}

for file_name, expected_rows in required_files.items():

    file_path = output_folder / file_name

    if not file_path.exists():

        validation_results.append({
            "file_name": file_name,
            "expected_rows": expected_rows,
            "actual_rows": None,
            "status": "FAIL",
            "details": "File not found"
        })

        print("MISSING:", file_name)
        continue

    try:

        data = pd.read_csv(file_path)

        actual_rows = len(data)

        if actual_rows == expected_rows:
            status = "PASS"
            details = "Row count verified"
        else:
            status = "FAIL"
            details = "Unexpected row count"

        datasets[file_name] = data

        validation_results.append({
            "file_name": file_name,
            "expected_rows": expected_rows,
            "actual_rows": actual_rows,
            "status": status,
            "details": details
        })

        print(
            f"{status}: {file_name} "
            f"({actual_rows} rows)"
        )

    except Exception as error:

        validation_results.append({
            "file_name": file_name,
            "expected_rows": expected_rows,
            "actual_rows": None,
            "status": "FAIL",
            "details": str(error)
        })

        print("ERROR:", file_name, error)

print("\nSTEP 2: VALIDATING ROUTE COUNTS")

if "inefficient_route_candidates.csv" in datasets:

    candidate_count = datasets[
        "inefficient_route_candidates.csv"
    ]["route_id"].nunique()

    print("Unique candidate routes:", candidate_count)

    if candidate_count != 51:
        validation_results.append({
            "file_name": "Candidate route count",
            "expected_rows": 51,
            "actual_rows": candidate_count,
            "status": "FAIL",
            "details": "Unexpected candidate route count"
        })
    else:
        validation_results.append({
            "file_name": "Candidate route count",
            "expected_rows": 51,
            "actual_rows": candidate_count,
            "status": "PASS",
            "details": "Candidate route count verified"
        })

print("\nSTEP 3: VALIDATING ROUTE PAIR ANALYSIS")

if "all_route_pair_similarities.csv" in datasets:

    pair_count = len(
        datasets["all_route_pair_similarities.csv"]
    )

    print("Route pairs compared:", pair_count)

    if pair_count != 1275:
        validation_results.append({
            "file_name": "Route pair count",
            "expected_rows": 1275,
            "actual_rows": pair_count,
            "status": "FAIL",
            "details": "Unexpected route pair count"
        })
    else:
        validation_results.append({
            "file_name": "Route pair count",
            "expected_rows": 1275,
            "actual_rows": pair_count,
            "status": "PASS",
            "details": "Route pair count verified"
        })

print("\nSTEP 4: VALIDATING FREQUENCY RECOMMENDATIONS")

if "trip_frequency_recommendations.csv" in datasets:

    frequency_data = datasets[
        "trip_frequency_recommendations.csv"
    ]

    print("Routes analyzed:", len(frequency_data))

    if len(frequency_data) != 51:
        validation_results.append({
            "file_name": "Frequency recommendation count",
            "expected_rows": 51,
            "actual_rows": len(frequency_data),
            "status": "FAIL",
            "details": "Unexpected frequency recommendation count"
        })
    else:
        validation_results.append({
            "file_name": "Frequency recommendation count",
            "expected_rows": 51,
            "actual_rows": len(frequency_data),
            "status": "PASS",
            "details": "Frequency recommendation count verified"
        })

print("\nSTEP 5: VALIDATING OPTIMIZATION IMPACT")

if "route_optimization_impact.csv" in datasets:

    impact = datasets["route_optimization_impact.csv"]

    required_impact_columns = {
        "current_scheduled_trips",
        "proposed_scheduled_trips",
        "trip_count_change"
    }

    if required_impact_columns.issubset(impact.columns):

        current_total = int(
            impact["current_scheduled_trips"].sum()
        )

        proposed_total = int(
            impact["proposed_scheduled_trips"].sum()
        )

        additional_total = int(
            impact["trip_count_change"].sum()
        )

        consistent = (
            proposed_total - current_total == additional_total
            and (impact["proposed_scheduled_trips"] >=
                 impact["current_scheduled_trips"]).all()
        )

        print("Current scheduled trips:", current_total)
        print("Proposed scheduled trips:", proposed_total)
        print("Additional scheduled trips:", additional_total)

        validation_results.append({
            "file_name": "Optimization impact consistency",
            "expected_rows": "Consistent totals",
            "actual_rows": (
                f"{current_total} -> {proposed_total}"
            ),
            "status": "PASS" if consistent else "FAIL",
            "details": (
                "Impact calculations consistent"
                if consistent else "Impact calculations inconsistent"
            )
        })

    else:

        validation_results.append({
            "file_name": "Optimization impact consistency",
            "expected_rows": "Required columns",
            "actual_rows": "Missing columns",
            "status": "FAIL",
            "details": "Impact columns are incomplete"
        })

print("\nSTEP 6: GENERATING FINAL VALIDATION REPORT")

report = pd.DataFrame(validation_results)

report_file = output_folder / "week6_validation_report.csv"

report.to_csv(report_file, index=False)

total_checks = len(report)
passed_checks = int((report["status"] == "PASS").sum())
failed_checks = int((report["status"] == "FAIL").sum())

print("\nVALIDATION SUMMARY")

print("Total checks:", total_checks)
print("Passed checks:", passed_checks)
print("Failed checks:", failed_checks)

print("\nVALIDATION REPORT:")
print(report_file)

print("\n" + "=" * 65)

if failed_checks == 0:

    print("WEEK 6 FINAL VALIDATION: PASS")
    print("All required output checks passed.")

else:

    print("WEEK 6 FINAL VALIDATION: FAIL")
    print("Please investigate the failed checks.")

print("=" * 65)
