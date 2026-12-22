# Data Auditor

Data Auditor helps people understand a CSV dataset before they use it in an analysis or machine learning project. It shows the data clearly, suggests column data types, and runs fast quality checks without changing the original file.

**Live app:** [dataset-auditor.onrender.com](https://data-auditor.onrender.com)

## Problem statement

A person preparing data for a school project, work analysis, or model often starts with a CSV that looks usable but contains hidden problems. A missing value, a misspelled number, a duplicated row, or an incorrect column type can waste time or produce misleading results.

## Solution

Finding those issues by hand is slow and easy to miss. Data Auditor gives the person a simple first review before deeper analysis begins.

It provides a clear two-step workflow:

1. Upload or provide a CSV.

-> Review the dataset summary and suggested column data types.

2. Confirm or correct every type.

-> Run the audit and review the issues.

The project checks values that do not fit their data type, missing data, duplicate rows, unusually rare values, and Interquartile range outliers. Results can be read on screen or downloaded as JSON or PDF.

## Live demo and screenshots

Try the deployed app: [dataset-auditor.onrender.com](https://data-auditor.onrender.com)

A small demonstration dataset and matching reports are included in [`examples`](examples):

- [`demo_audit.csv`](examples/demo_audit.csv)
- [`demo_audit_report.json`](examples/demo_audit_report.json)
- [`demo_audit_report.pdf`](examples/demo_audit_report.pdf)

Desktop preview:

![Data Auditor dataset preview](examples/screenshots/demo_preview.png)

Desktop results (Dashboard):

![Data Auditor audit dashboard](examples/screenshots/demo_dashboard_result.png)

Desktop results (Numeric and Issues summary):

![Data Auditor audit summary](examples/screenshots/demo_summary_result.png)

Desktop results (An example check - Data type check):

![Data Auditor audit data type](examples/screenshots/demo_example_check.png)


## Key features

- Dataset preview and per-column report
- Suggested data types for user review
- Check validity for data type, missing values, duplicate rows, unusually rare values, and Interquartile range outliers
- Numeric summary for confirmed number columns
- JSON reports for structured review and PDF reports for sharing
- Streamlit interface and command-line interface
- Docker support for a reproducible local setup

## System architecture

```mermaid
flowchart LR
    User[Person] --> UI[Streamlit app or CLI]
    UI --> Loader[CSV loader]
    Loader --> Preview[Dataset profile and type suggestions]
    Preview --> Confirmation[User confirms types]
    Confirmation --> Pipeline[Audit pipeline]
    Pipeline --> Checks[Data type, missing values, duplicate rows, unusually rare text values, and Interquartile range checks]
    Checks --> Report[Structured report]
    Report --> JSON[JSON export]
    Report --> PDF[PDF export]
```

The main pieces are:

- `app.py`: interactive command-line entry point
- `streamlit_app.py`: browser interface
- `auditor/loader.py`: reads and validates CSV files
- `auditor/pipeline.py`: coordinates preview and final audit stages
- `auditor/data_type.py`: suggests types and validates confirmed types
- `auditor/profiler.py`: profiles columns and finds missing or duplicate values
- `auditor/category.py`: finds unusually rare values in text columns with few unique values
- `auditor/outliers.py`: identifies values outside the Interquartile range
- `auditor/export.py` and `auditor/pdf_export.py`: prepare downloadable reports
- `auditor/results.py`: creates consistent finding and summary structures

See [AUDIT_RETURN_SCHEMA.md](AUDIT_RETURN_SCHEMA.md) for the complete report format.

## Technical design decisions

**The person confirms data types.** Automatic suggestions are helpful, but some data are confusing to be classified. User confirms data types would help the auditor control validation and number/text checks.

**Results keep original values.** JSON issues include source values and stable row positions, making it possible to inspect the original CSV record.

**Warnings are different from errors.** Values that do not fit their data type are errors. Unusually rare text values and Interquartile range outliers are warnings because they may be valid but unusual values.

**Missing values use a small shared convention.** Nulls, blank text, and common markers such as `n/a`, `none`, `null`, and `empty` are treated consistently.

**Duplicate column names are rejected.** Column names must be unique so issues and confirmed data types remain unambiguous.

**The Docker setup uses exact direct dependencies.** Repeated builds use pinned pandas, NumPy, Streamlit, and ReportLab versions.

## Installation and usage

### Requirements

- Python 3.11 or newer for local setup
- Docker Desktop if using containers

### Local virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Run the web app

```powershell
streamlit run streamlit_app.py
```

Open the local URL shown by Streamlit, upload a CSV, review the suggestions, confirm the types, and run the audit.

### Run the CLI

```powershell
python app.py examples/clean_index_beers.csv
```

Enter `Y` to accept the suggestions, or select individual columns to change their confirmed data types.

### Run with Docker

```powershell
docker build -t data-auditor:local .
docker run --rm -p 8501:8501 data-auditor:local
```

Open <http://localhost:8501>.

## Using the audit from Python

```python
import pandas as pd

from auditor.pipeline import prepare_audit, run_auditor

frame = pd.read_csv("your-data.csv")
preview = prepare_audit(frame)

confirmed_types = {
    "amount": "float",
    "label": "string",
}
report = run_auditor(frame, confirmed_types)
```

The confirmed data type mapping must include every column. The preparation result is suitable for a review screen, while the final report contains all checks and issues.

## Benchmark results

The bundled benchmarks compare paired dirty and clean flight or beer CSV files using fixed confirmed data types. The dirty-and-clean dataset benchmark pattern comes from [Raha](https://github.com/BigDaMa/raha), a research project for configuration-free data error detection and correction. Raha provides sample datasets and benchmark code for comparing detected or corrected errors with known clean values.

```powershell
python benchmark_flights.py
python benchmark_beers.py
python benchmark_raha.py
```

Precision is the share of predicted issues that are correct. Recall is the share of actual issues detected. F1 combines precision and recall into one score.

| Dataset | Missing P / R / F1 | Data type P / R / F1 | Unusually rare text P / R / F1 | Interquartile range P / R / F1 | Combined P / R / F1 |
|---|---|---|---|---|---|
| Flights | 1.0000 / 1.0000 / 1.0000 | 1.0000 / 1.0000 / 1.0000 | 0.0000 / 0.0000 / 0.0000 | 0.0000 / 0.0000 / 0.0000 | 0.7171 / 0.5610 / 0.6295 |
| Beers | 0.1058 / 1.0000 / 0.1914 | 0.9994 / 1.0000 / 0.9997 | 0.0024 / 0.0006 / 0.0010 | 0.0000 / 0.0000 / 0.0000 | 0.6245 / 0.9619 / 0.7573 |
| Hospital | 0.0000 / 0.0000 / 0.0000 | 0.0995 / 1.0000 / 0.1809 | 0.9224 / 0.0313 / 0.0606 | 1.0000 / 0.0290 / 0.0563 | 0.0953 / 0.0939 / 0.0946 |
| Rayyan | 0.0446 / 1.0000 / 0.0854 | 0.0000 / 0.0000 / 0.0000 | 0.0000 / 0.0000 / 0.0000 | 0.0000 / 0.0000 / 0.0000 | 0.0407 / 0.0791 / 0.0538 |
| Tax | 0.0000 / 0.0000 / 0.0000 | 1.0000 / 1.0000 / 1.0000 | 0.0029 / 0.0087 / 0.0044 | 0.2056 / 0.1124 / 0.1453 | 0.0350 / 0.1241 / 0.0546 |
| **Overall** | 0.3296 / 1.0000 / 0.4958 | 0.8288 / 1.0000 / 0.9064 | 0.0032 / 0.0088 / 0.0047 | 0.2063 / 0.1041 / 0.1383 | 0.0471 / 0.1570 / 0.0724 |

**Overall interpretation:** Missing-value and data type checks perform strongly across the five pairs, especially data types with 1.000 recall and a 0.9064 overall F1. The missing-value result should be read with care because the Beers, Hospital, Rayyan, and Tax fixtures produce some text-missing predictions not found in the check-specific ground truth.

The notable dataset-specific results are that Flights and Tax both reach perfect data-type performance, Beers has perfect missing-value recall, and Hospital has perfect precision for Interquartile range warnings despite low recall. Rayyan has broad missing-value overprediction and no detected data-type or warning true positives. The unusually rare text and Interquartile range warning checks have low or zero recall in several datasets.

The overall warning scores are lower than data type and missing-value scores. Missing and data type checks use check-specific ground truth. Unusually rare text and Interquartile range warnings are currently compared with every changed cell, so their low scores do not by themselves show that a warning is useless. These benchmarks are small, fixed-fixture checks, not general evidence of real-world performance.

## Testing

The project uses Python's built-in `unittest` framework. Run the complete suite from the repository root:

```powershell
python -m unittest discover -s tests -v
```

The current suite has 51 tests covering loading, profiles, missing values, duplicate rows, data type conversion, date and True/False values, unusually rare text values, Interquartile range detection, PDF export, JSON export, and pipeline behavior.

The pinned setup was also tested in a fresh Python 3.11 environment, and the Docker image was built and checked with the Streamlit health endpoint.

## Known limitations

- Data type validation checks formatting and compatibility, not whether a factually correct-looking value is true in the real world.
- Unusually rare text values and Interquartile range outliers are prompts for review, not proof that a value is wrong.
- The app does not create a standardized, cleaned CSV file.
- A date written only as numbers, such as `20260101`, is rejected. A date with separators, such as `2026-01-01`, is safer.
- The public app has no login or access controls. Uploaded CSV data is processed in memory, but sensitive files should not be used unless appropriate controls are added.
- The report in Python contains pandas objects and original source values. Use the JSON export for a portable report.
- The app is hosted on a free instance that may pause while inactive, so the first visit after inactivity can take longer.
