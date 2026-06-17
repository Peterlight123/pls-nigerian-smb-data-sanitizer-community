# Community Edition vs Pro Edition

## Purpose of the Community Edition

The Community Edition is a fully functional, open-source release of the
PLS Nigerian SMB Data Sanitizer. It is published on GitHub to:

- Demonstrate professional Python and data engineering practices
- Serve as a portfolio project for developers and data engineers
- Provide a practical tool for small-scale data cleaning work
- Show potential buyers what the codebase looks like before purchasing Pro

The Community Edition contains no artificial limitations, broken features,
or disabled code. Every feature it includes works correctly and is tested.

---

## Purpose of the Pro Edition

The Pro Edition is a commercial release that extends the Community Edition
with tooling, datasets, and documentation aimed at professional use cases:

- Teams processing large or repeated data files
- Developers building pipelines for clients
- Engineers benchmarking performance before deployment
- Buyers who want a complete, documented, production-ready package

---

## What each edition includes

### Community Edition (this repository)

- Full pipeline source code (`src/`)
- CLI entry point (`main.py`)
- Unit and integration tests (`tests/`)
- Easy example dataset (1,000 rows, low corruption)
- Quick start documentation
- MIT License

### Pro Edition

Everything in the Community Edition, plus:

- Medium example dataset (10,000 rows)
- Hard example dataset (50,000 rows)
- Enterprise Nightmare dataset (100,000 rows, 30% corruption)
- Dataset generator CLI (`tools/generate_messy_dataset.py`)
  Supports `--rows`, `--output`, `--duplicate-rate`, `--corruption-rate`
- Benchmark suite (`benchmarks/benchmark_pipeline.py`)
  Measures ingestion, per-stage sanitization, and full pipeline timing
- Architecture documentation
- Troubleshooting guide
- Sample quality report with benchmark results
- Product overview document
- Gumroad product materials (description, FAQ, installation guide, release notes)
- Commercial-ready package

---

## How to upgrade

<!-- TODO: Replace GUMROAD_LINK_COMING_SOON with your Gumroad product URL before publishing. -->
The Pro Edition is available at: GUMROAD_LINK_COMING_SOON

After purchase you will receive a zip file containing the complete Pro Edition
directory. Unzip it, install the same `requirements.txt`, and run the pipeline
with any of the included datasets or generate your own with the dataset
generator.

---

## Feature comparison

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

## License

The Community Edition is released under the MIT License. You may use,
modify, and distribute it in personal and commercial projects.

The Pro Edition is also released under the MIT License and includes the
same usage rights, along with the additional assets described above.
