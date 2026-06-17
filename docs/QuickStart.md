# Quick Start Guide — Community Edition

## Requirements

- Python 3.11 or later
- pip

No Docker, no cloud account, no additional system configuration required.
Works on Linux, macOS, and Windows with VS Code.

---

## Step 1 — Get the project

Clone from GitHub:

```bash
git clone https://github.com/your-username/pls-nigerian-smb-data-sanitizer.git
cd pls_nigerian_smb_data_sanitizer_community
```

Or download and unzip the archive:

```bash
unzip pls-nigerian-smb-data-sanitizer-community.zip
cd pls_nigerian_smb_data_sanitizer_community
```

---

## Step 2 — Create a virtual environment

Linux / macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows (Command Prompt):

```
python -m venv .venv
.venv\Scripts\activate.bat
```

Windows (PowerShell):

```
python -m venv .venv
.venv\Scripts\Activate.ps1
```

---

## Step 3 — Install dependencies

```bash
pip install -r requirements.txt
```

---

## Step 4 — Run the pipeline

```bash
python main.py --input sample_transactions.csv
```

Expected output:

```
Done. 39 records cleaned (2 duplicate(s) removed).
Output  : data/processed/sample_transactions_cleaned.csv
Report  : logs/quality_report.txt
Duration: 44.23 ms

----------------------------------------------------------------
PLS Nigerian SMB Data Sanitizer  |  Community Edition
...
----------------------------------------------------------------
```

---

## Step 5 — View the quality report

```bash
python main.py --input sample_transactions.csv --report
```

The full quality report prints to the terminal and is saved to
`logs/quality_report.txt`.

---

## Run with the example dataset

```bash
python main.py --input examples/easy_dataset.csv --report
```

---

## Run the tests

```bash
python -m unittest tests/test_pipeline.py -v
```

---

## CLI reference

| Flag | Description |
|---|---|
| `--input FILE` | Path to the raw input CSV file (required) |
| `--output FILE` | Destination for cleaned CSV (default: `data/processed/`) |
| `--log-level LEVEL` | DEBUG, INFO, WARNING, ERROR (default: INFO) |
| `--report` | Print the quality report to the terminal |

---

## Pro Edition

The Pro Edition includes enterprise-scale datasets, a dataset generator,
a benchmark suite, and extended documentation.

<!-- TODO: Replace GUMROAD_LINK_COMING_SOON with your Gumroad product URL before publishing. -->
Pro Version: GUMROAD_LINK_COMING_SOON
