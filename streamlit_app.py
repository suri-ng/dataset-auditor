import streamlit as st
from hashlib import sha256
from io import BytesIO
import pandas as pd
from auditor.pipeline import prepare_audit, run_auditor
from auditor.data_type import SUPPORTED_TYPES
from auditor.export import to_export_json, to_export_pdf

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
    "iqr": "Outliers",
}

STATUS_LABELS = {
    "complete": "Finished",
    "skipped": "Not checked",
}

CHECK_DESCRIPTIONS = {
    "type": "Checks whether each nonmissing value fits the data type selected for its column. Expected: all values fit, or one or more values that do not fit are listed.",
    "missing": "Checks for empty values and common missing-value markers such as 'n/a', 'none', 'null', and 'empty'. Expected: no missing values, or each missing cell is listed.",
    "duplicates": "Checks the dataset for rows that repeat an earlier row. Expected: no duplicate rows, or each repeated row after the first copy is listed.",
    "category": "Checks confirmed text columns for values that appear less often than 1% in a low-cardinality column. Expected: no unusually rare text values, or each matching row is listed for review.",
    "iqr": "Checks confirmed whole-number and decimal-number columns for values outside the usual Interquartile range. Expected: no unusual values, or possible outliers are listed for review.",
}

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

def _plain_type(type_name):
    return TYPE_LABELS.get(type_name, type_name)

def _plain_reason(reason):
    replacements = {
        "The column's name looks identifier-like": "This column looks like it stores IDs or codes.",
        "The column's name looks likely an identifier": "This column looks like it stores IDs or codes.",
        "Some column's values have leading zero": "Some values start with zero, so text is safer.",
        "No Boolean, numeric, or date candidate met the required confidence threshold.": "This column is best described as text.",
        "Values accepted Boolean representations such as true/false, yes/no, or 1/0.": "The values are mostly yes/no or true/false.",
        "Values can be converted to numbers. Some compatible values contain decimals, so float is more appropriate than integer.": "These values are numbers with decimal points.",
        "the column name appears date-related and values have a date-like structure.": "This column contains date-shaped values.",
        "No nonmissing values": "No nonmissing values",
        "incompatible": "do not fit",
        "compatible": "fit",
    }
    plain = reason
    for old_text, new_text in replacements.items():
        plain = plain.replace(old_text, new_text)
    return plain

def _plain_profile(profile):
    display_profile = profile.rename(columns={
        "column": "Column",
        "data_type": "Original data type",
        "non_missing_count": "Nonmissing values",
        "missing_count": "Missing values",
        "unique_count": "Unique values",
    }).copy()
    display_profile["Original data type"] = display_profile["Original data type"].replace(
        {"str": "Text", "string": "Text", "int64": "Whole number", "float64": "Decimal number", "bool": "True or false", "object": "Mixed text and values"}
    )
    return display_profile

st.title("Dataset Auditor")
st.write("Upload a CSV file for a data summary and run an audit")

uploaded_file = st.file_uploader("Choose a CSV file", type="csv")
if uploaded_file is None:
    st.info("Choose a CSV file to begin")
    st.stop()

file_bytes = uploaded_file.getvalue()
source_digest = sha256(file_bytes).hexdigest()
if st.session_state.get("source_digest") != source_digest:
    st.session_state["source_digest"] = source_digest
    st.session_state.pop("report", None)

try:
    df = pd.read_csv(BytesIO(file_bytes))
except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError) as error:
    st.error(f"Could not read this CSV: {error}")
    st.stop()

if df.empty:
    st.error("The CSV has no data rows.")
    st.stop()

st.subheader("Dataset preview")
st.dataframe(df.head(10))

preview = prepare_audit(df)

st.subheader("Dataset summary")
summary = preview["dataset_summary"]
st.write(f"Rows: {summary['number_of_rows']}")
st.write(f"Columns: {summary['number_of_columns']}")
st.write(f"Number of duplicate rows: {summary['duplicate_rows']}")

st.subheader("Column summary")
profile = preview["column_profile"]
st.dataframe(_plain_profile(profile), hide_index=True)

if "report" not in st.session_state:
    st.subheader("Suggested data types")

    type_options = [
        "Choose a data type",
        "string",
        "integer",
        "float",
        "boolean",
        "date",
    ]
    with st.form(f"type_confirmation_{source_digest}"):
        confirmed_types = {}
        for suggestion in preview["type_suggestions"]:
            column = suggestion["column"]
            suggested = suggestion["suggested_type"]
            starting_position = (
                type_options.index(suggested) if suggested in SUPPORTED_TYPES else 0
            )

            left, middle, right = st.columns([1.15, 2.5, 1.35])
            with left:
                st.markdown(f"**{column}**")
                st.caption(f"Suggested: {_plain_type(suggested)}")
            with middle:
                st.write(_plain_reason(suggestion["reason"]))
            with right:
                confirmed_types[column] = st.selectbox(
                    "Data type",
                    options=type_options,
                    format_func=lambda option: "Choose a data type" if option == "Choose a type" or option == "Choose a data type" else _plain_type(option),
                    index=starting_position,
                    key=f"type_{source_digest}_{column}",
                    label_visibility="collapsed",
                )

        st.markdown("<div style='height: 0.25rem'></div>", unsafe_allow_html=True)
        left_space, submit_area, right_space = st.columns([1, 1.25, 1])
        with submit_area:
            submitted = st.form_submit_button(
                "Confirm types and run audit",
                use_container_width=True,
                type="primary",
            )

    if submitted:
        unresolved = [
            column for column, selected_type in confirmed_types.items()
            if selected_type == "Choose a data type"
        ]
        if unresolved:
            st.error("Choose a type for: " + ", ".join(unresolved))
        else:
            st.session_state["report"] = run_auditor(df, confirmed_types)
            st.rerun()

else:
    report = st.session_state["report"]

    st.subheader("Confirmed data types")
    st.dataframe(
        pd.DataFrame([
            {"Column": column, "Data type": _plain_type(selected_type)}
            for column, selected_type in report["confirmed_types"].items()
        ]),
        hide_index=True,
    )
    st.caption("Data types are fixed for this audit. Upload a different CSV to start a new review.")

    st.subheader("Audit results")

    first, second, third, fourth = st.columns(4)

    first.metric("Rows", report["dataset_summary"]["number_of_rows"])
    second.metric("Missing cells", report["missing_totals"]["total"])
    third.metric("Errors", report["finding_totals"]["by_severity"]["error"])
    fourth.metric("Warning", report["finding_totals"]["by_severity"]["warning"])

    st.subheader("Numeric summary")
    numeric_summary = report["numeric_summary"]
    if numeric_summary.empty:
        st.info("No columns were confirmed as whole numbers or decimal numbers.")
    else:
        st.caption("Computed from confirmed numeric values. Median is the middle value (Q2).")
        numeric_display = numeric_summary.T.rename(columns={
            "count": "Confirmed count",
            "mean": "Mean",
            "std": "Spread of values",
            "min": "Min",
            "q1": "Q1 (25%)",
            "median_q2": "Median (Q2)",
            "q3": "Q3 (75%)",
            "max": "Max",
        })
        numeric_display.index.name = "Column"
        st.dataframe(numeric_display.reset_index(), hide_index=True)

    st.subheader("Issues found")
    check_counts = pd.Series(report["finding_totals"]["by_check"])
    check_counts.index = [CHECK_LABELS.get(name, name) for name in check_counts.index]
    st.bar_chart(check_counts)

    check_name = st.selectbox(
        "Choose a check to inspect",
        options=list(report["checks"]),
        format_func=lambda check_name: CHECK_LABELS.get(check_name, check_name),
    )
    st.caption(CHECK_DESCRIPTIONS.get(check_name, "Review the results for this check."))

    check_rows = []
    for result in report["checks"][check_name]:
        check_rows.append({
            "Column": result["column"] if result["column"] is not None else "Whole dataset",
            "Result": STATUS_LABELS.get(result["status"], result["status"]),
            "Result details": CLASSIFICATION_LABELS.get(result["classification"], result["classification"]),
            "Issue count": result["metrics"]["finding_count"],
            "Reason": _plain_reason(result["reason"]),
        })
    st.dataframe(pd.DataFrame(check_rows), hide_index=True)

    st.subheader("Download the report")
    json_column, pdf_column = st.columns(2)
    with json_column:
        st.download_button(
            label="Download JSON report",
            data=to_export_json(report),
            file_name="audit_report.json",
            mime="application/json",
            use_container_width=True,
        )
    with pdf_column:
        st.download_button(
            label="Download PDF report",
            data=to_export_pdf(report),
            file_name="audit_report.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
