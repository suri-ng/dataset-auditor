"""Terminal views of the structured audit results."""


TYPE_LABELS = {
    "string": "Text",
    "integer": "Whole number",
    "float": "Decimal number",
    "boolean": "True or false",
    "date": "Date",
}

CHECK_LABELS = {
    "type": "Data type",
    "missing": "Missing values",
    "duplicates": "Duplicate rows",
    "category": "Unusually rare text values",
    "iqr": "Interquartile range",
}

STATUS_LABELS = {"complete": "Finished", "skipped": "Not checked"}

CLASSIFICATION_LABELS = {
    "all_values_valid": "All values fit",
    "invalid_values_detected": "Some values do not fit",
    "no_nonmissing_values": "No nonmissing values",
    "missing_values_detected": "Missing values found",
    "no_missing_values": "No missing values",
    "duplicate_rows_detected": "Duplicate rows found",
    "no_duplicate_rows": "No duplicate rows",
    "rare_categories_detected": "Unusually rare text values found",
    "no_rare_categories": "No unusually rare text values",
    "high_cardinality": "Many unique values",
    "not_string": "Not checked for text values",
    "not_numeric": "Not checked for number values",
    "no_valid_numeric_values": "No confirmed numeric values",
    "outliers_detected": "Unusual values found",
    "no_outliers_detected": "No unusual values",
}

METRIC_LABELS = {
    "values_total": "Values in total",
    "values_present": "Nonmissing values",
    "values_tested": "Values checked",
    "finding_count": "Issue count",
    "finding_percentage": "Issue percentage",
    "current_pandas_type": "Original data type",
    "expected_type": "Data type",
    "unique_count": "Number of unique values",
    "cardinality_ratio": "Unique-value ratio",
    "cardinality_threshold": "Unique-value threshold",
    "rare_threshold": "Rare-value threshold",
    "q1": "Q1",
    "q3": "Q3",
    "iqr": "Interquartile range",
    "lower_bound": "Interquartile range lower end",
    "upper_bound": "Interquartile range upper end",
}


def display_profile(df, dataset_summary, column_profile):
    print("\nDATA PREVIEW")
    print("=" * 60)
    print(df.head())

    print("\nDATA SUMMARY")
    print("=" * 60)
    print(f"Rows: {dataset_summary['number_of_rows']}")
    print(f"Columns: {dataset_summary['number_of_columns']}")
    print(f"Duplicate rows: {dataset_summary['duplicate_rows']}")

    print("\nCOLUMN SUMMARY")
    print("=" * 60)
    print(column_profile.to_string(index=False))


def display_type_suggestions(type_suggestions):
    print("\nSUGGESTED DATA TYPES")
    print("=" * 60)
    for result in type_suggestions:
        confidence = result["confidence"]
        confidence_text = f" ({confidence}% fit)" if confidence is not None else ""
        print(f"{result['column']}: {TYPE_LABELS.get(result['suggested_type'], result['suggested_type'])}{confidence_text}")
        print(f"  Reason: {result['reason']}")
        if result["multiple_candidates"]:
            candidates = ", ".join(
                f"{TYPE_LABELS.get(candidate['type'], candidate['type'])} ({candidate['confidence']}%)"
                for candidate in result["candidates"]
            )
            print(f"  Alternatives: {candidates}")


def display_numeric_summary(numeric_summary):
    print("\nNUMERIC SUMMARY")
    print("=" * 60)
    if numeric_summary.empty:
        print("No confirmed numeric columns were available.")
    else:
        print(numeric_summary.to_string())


def display_check_results(title, results):
    print(f"\n{title}")
    print("=" * 60)
    for result in results:
        print(f"\nColumn: {result['column'] if result['column'] is not None else 'whole dataset'}")
        print(f"Result: {STATUS_LABELS.get(result['status'], result['status'])}")
        print(f"Result details: {CLASSIFICATION_LABELS.get(result['classification'], result['classification'])}")
        print(f"Reason: {result['reason']}")
        for name, value in result["metrics"].items():
            print(f"{METRIC_LABELS.get(name, name)}: {value}")
        for finding in result["findings"]:
            print(
                f"  Row {finding['row_position']} "
                f"(index {finding['row_index']}): {finding['value']!r} "
                f"- {finding['message']}"
            )


def display_type_issues(df, results):
    display_check_results("DATA TYPE REVIEW", results)


def display_missing_report(df, results):
    display_check_results("MISSING VALUES", results)


def display_duplicate_report(results):
    display_check_results("DUPLICATE ROWS", results)


def display_category_issues(df, results):
    display_check_results("UNUSUALLY RARE TEXT VALUES", results)


def display_outliers_report(df, results):
    display_check_results("INTERQUARTILE RANGE REVIEW", results)
