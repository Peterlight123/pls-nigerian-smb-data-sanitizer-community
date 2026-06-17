# PLS Nigerian SMB Data Sanitizer — Community Edition

A production-grade Python data engineering pipeline for sanitizing and
standardizing Nigerian SME transaction data.

This is the Community Edition, published as a free portfolio project.
A Pro Edition with additional datasets, tooling, and documentation is
available separately.

---

## Pro Edition

The Pro Edition includes enterprise-scale example datasets, a dataset
generator, a benchmark suite, extended documentation, and a commercial-ready
package.

<!-- TODO: Replace GUMROAD_LINK_COMING_SOON with your Gumroad product URL before publishing. -->
Pro Version: GUMROAD_LINK_COMING_SOON

---

## Community vs Pro

| Feature                        | Community | Pro |
| ------------------------------ | --------- | --- |
| Phone Sanitization             | Yes       | Yes |
| Currency Cleaning              | Yes       | Yes |
| Date Standardization           | Yes       | Yes |
| Missing Value Handling         | Yes       | Yes |
| Duplicate Removal              | Yes       | Yes |
| Quality Report                 | Yes       | Yes |
| CLI (argparse)                 | Yes       | Yes |
| Structured Logging             | Yes       | Yes |
| Unit Tests                     | Yes       | Yes |
| Easy Dataset (1,000 rows)      | Yes       | Yes |
| Medium Dataset (10,000 rows)   | No        | Yes |
| Hard Dataset (50,000 rows)     | No        | Yes |
| Enterprise Dataset (100k rows) | No        | Yes |
| Dataset Generator              | No        | Yes |
| Benchmark Suite                | No        | Yes |
| Architecture Documentation     | No        | Yes |
| Troubleshooting Guide          | No        | Yes |
| Gumroad Product Materials      | No        | Yes |
| Commercial License             | No        | Yes |

---

## Features

- Multi-encoding CSV ingestion (UTF-8, latin-1, cp1252) with automatic fallback
- Nigerian phone number normalization to E.164 format (+234XXXXXXXXXX)
- Currency cleaning: strips Naira symbols, NGN text, commas, parenthesised negatives
- Mixed date-format standardization to YYYY-MM-DD using fully vectorized operations
- Configurable missing-value handling per column (drop, ffill, bfill, scalar fill)
- Duplicate row removal
- Post-clean validation with per-field quality metrics
- Quality report saved to `logs/quality_report.txt`
- Structured timestamped logging to console and file
- CLI via `argparse`
- Unit and integration tests

---

## Quick start

```bash
pip install -r requirements.txt
python main.py --input sample_transactions.csv --report
```

See `docs/QuickStart.md` for the full setup guide.

---

## Project structure

```
pls_nigerian_smb_data_sanitizer_community/
├── data/
│   ├── raw/                      Input CSV files
│   └── processed/                Cleaned output CSV files
├── docs/
│   └── QuickStart.md             Installation and first run
├── examples/
│   └── easy_dataset.csv          1,000 rows, low corruption
├── logs/                         Timestamped log files and quality reports
├── screenshots/
│   └── CAPTURE_INSTRUCTIONS.md  How to capture product screenshots
├── src/
│   ├── __init__.py
│   ├── logger.py                 Centralised logging configuration
│   ├── pipeline.py               PLSNigerianSMBPipeline orchestrator
│   ├── sanitizers.py             Phone, currency, and date sanitizers
│   ├── utilities.py              @profile_execution_time and helpers
│   └── validators.py             Post-clean quality validators
├── tests/
│   └── test_pipeline.py          Unit and integration tests
├── COMMUNITY_VERSION.md
├── LICENSE                       MIT
├── README.md
├── main.py                       CLI entry point
├── requirements.txt
└── sample_transactions.csv       Included messy demo dataset
```

---

## CLI reference

```
python main.py --input FILE [--output FILE] [--log-level LEVEL] [--report]
```

| Flag | Description |
|---|---|
| `--input FILE` | Path to the raw input CSV (required) |
| `--output FILE` | Destination for cleaned CSV (default: `data/processed/`) |
| `--log-level LEVEL` | DEBUG / INFO / WARNING / ERROR (default: INFO) |
| `--report` | Print the full quality report to the terminal |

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

## Requirements

- Python 3.11+
- pandas 2.0+
- numpy 1.26+
- No Docker, no cloud services

---

## License

MIT License — see `LICENSE`.

This project may be used freely in personal and commercial projects.

---

## Pro Edition

<!-- TODO: Replace GUMROAD_LINK_COMING_SOON with your Gumroad product URL before publishing. -->
The Pro Edition is available at: GUMROAD_LINK_COMING_SOON

See `COMMUNITY_VERSION.md` for a full description of what the Pro Edition
includes and how to upgrade.
