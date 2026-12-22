import argparse
from pathlib import Path

import pandas as pd

from auditor.loader import load_csv
from auditor.pipeline import run_auditor
from benchmark_flights import (
    _prepare_pair,
    actual_dirty_cells,
    actual_missing_error_cells,
    actual_type_error_cells,
    calculate_metrics,
    category_predictions,
    display_metrics,
    missing_predictions,
    outlier_predictions,
    type_predictions,
)


PROJECT_ROOT = Path(__file__).resolve().parent

DATASETS = {
    "hospital": {
        "dirty": PROJECT_ROOT / "examples" / "dirty_hospital.csv",
        "clean": PROJECT_ROOT / "examples" / "clean_hospital.csv",
        "key": "index",
        "types": {
            "index": "integer", "provider_number": "integer", "name": "string",
            "address_1": "string", "address_2": "string", "address_3": "string",
            "city": "string", "state": "string", "zip": "integer",
            "county": "string", "phone": "integer", "type": "string",
            "owner": "string", "emergency_service": "string", "condition": "string",
            "measure_code": "string", "measure_name": "string", "score": "float",
            "sample": "string", "state_average": "string",
        },
        "clean_renames": {
            "ProviderNumber": "provider_number", "HospitalName": "name",
            "Address1": "address_1", "Address2": "address_2", "Address3": "address_3",
            "City": "city", "State": "state", "ZipCode": "zip",
            "CountyName": "county", "PhoneNumber": "phone", "HospitalType": "type",
            "HospitalOwner": "owner", "EmergencyService": "emergency_service",
            "Condition": "condition", "MeasureCode": "measure_code",
            "MeasureName": "measure_name", "Score": "score", "Sample": "sample",
            "Stateavg": "state_average",
        },
    },
    "rayyan": {
        "dirty": PROJECT_ROOT / "examples" / "dirty_rayyan.csv",
        "clean": PROJECT_ROOT / "examples" / "clean_rayyan.csv",
        "key": "id",
        "types": {
            "id": "integer", "article_title": "string", "article_language": "string",
            "journal_title": "string", "jounral_abbreviation": "string",
            "journal_issn": "string", "article_jvolumn": "float",
            "article_jissue": "float", "article_jcreated_at": "date",
            "article_pagination": "string", "author_list": "string",
        },
    },
    "tax": {
        "dirty": PROJECT_ROOT / "examples" / "dirty_tax.csv",
        "clean": PROJECT_ROOT / "examples" / "clean_tax.csv",
        "key": "__benchmark_row__",
        "types": {
            "f_name": "string", "l_name": "string", "gender": "string",
            "area_code": "integer", "phone": "string", "city": "string",
            "state": "string", "zip": "integer", "marital_status": "string",
            "has_child": "string", "salary": "integer", "rate": "float",
            "single_exemp": "integer", "married_exemp": "integer",
            "child_exemp": "integer",
        },
    },
}


def _prepare_dataset(name):
    config = DATASETS[name]
    dirty_df = load_csv(config["dirty"])
    clean_df = load_csv(config["clean"])

    renames = config.get("clean_renames")
    if renames:
        clean_df = clean_df.rename(columns=renames)

    if list(dirty_df.columns) != list(clean_df.columns):
        raise ValueError(
            f"{name}: dirty and clean datasets must have identical columns after header alignment."
        )

    if name == "tax":
        dirty_df = dirty_df.copy()
        clean_df = clean_df.copy()
        dirty_df[config["key"]] = range(len(dirty_df))
        clean_df[config["key"]] = range(len(clean_df))
        config["types"][config["key"]] = "integer"

    return _prepare_pair(dirty_df, clean_df, config["key"]), config["types"]


def benchmark_dataset(name):
    (dirty_df, clean_df), confirmed_types = _prepare_dataset(name)
    report = run_auditor(dirty_df, confirmed_types)
    actual = actual_dirty_cells(dirty_df, clean_df)
    actual_missing = actual_missing_error_cells(dirty_df, clean_df, actual)
    actual_types = actual_type_error_cells(dirty_df, clean_df, confirmed_types, actual)
    checks = report["checks"]
    predictions = {
        "Missing-value detection": missing_predictions(checks["missing"]),
        "Data-type detection": type_predictions(checks["type"]),
        "Category detection": category_predictions(checks["category"]),
        "IQR outlier detection": outlier_predictions(checks["iqr"]),
    }
    ground_truths = {
        "Missing-value detection": actual_missing,
        "Data-type detection": actual_types,
        "Category detection": actual,
        "IQR outlier detection": actual,
    }

    print(f"\nAUDITOR BENCHMARK: RAHA {name.upper()}")
    print("=" * 60)
    metrics = {}
    for check_name, predicted in predictions.items():
        check_metrics = calculate_metrics(predicted, ground_truths[check_name])
        display_metrics(check_name, check_metrics)
        metrics[check_name] = check_metrics

    combined = set().union(*predictions.values())
    display_metrics("Combined auditor", calculate_metrics(combined, actual))
    return metrics


def main():
    parser = argparse.ArgumentParser(description="Benchmark Raha dirty/clean dataset pairs.")
    parser.add_argument("names", nargs="*", choices=DATASETS, default=list(DATASETS))
    args = parser.parse_args()
    for name in args.names:
        benchmark_dataset(name)


if __name__ == "__main__":
    main()
