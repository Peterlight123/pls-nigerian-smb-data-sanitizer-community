"""
main.py
-------
CLI entry point for the PLS Nigerian SMB Data Sanitizer — Community Edition.

Usage
-----
python main.py --input sample_transactions.csv
python main.py --input data/raw/transactions.csv --output data/processed/clean.csv
python main.py --input sample_transactions.csv --log-level DEBUG --report
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from src.pipeline import PLSNigerianSMBPipeline
from src.logger import get_logger

_DEFAULT_LOG_DIR = Path("logs")
_DEFAULT_OUTPUT_DIR = Path("data") / "processed"

# TODO: Replace GUMROAD_LINK_COMING_SOON with your Gumroad product URL before publishing.
_GUMROAD_LINK = "GUMROAD_LINK_COMING_SOON"

_COMMUNITY_NOTICE = f"""\

----------------------------------------------------------------
PLS Nigerian SMB Data Sanitizer  |  Community Edition

You are using the Community Edition.

Upgrade to the Pro Edition for:
  - Enterprise-scale datasets (10k, 50k, 100k rows)
  - Dataset generator (configurable rows, corruption rate)
  - Benchmark suite (per-stage and end-to-end timing)
  - Extended documentation (Architecture, Troubleshooting)
  - Gumroad product materials
  - Commercial-ready package

Pro Version: {_GUMROAD_LINK}
----------------------------------------------------------------
"""

logger = get_logger(__name__, log_dir=_DEFAULT_LOG_DIR)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pls_nigerian_smb_data_sanitizer_community",
        description=(
            "PLS Nigerian SMB Data Sanitizer (Community Edition) — "
            "A production-grade pipeline for cleaning Nigerian SME transaction data."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python main.py --input sample_transactions.csv\n"
            "  python main.py --input data/raw/txn.csv --output data/processed/clean.csv\n"
            "  python main.py --input sample_transactions.csv --log-level DEBUG --report\n"
        ),
    )

    parser.add_argument(
        "--input",
        type=Path,
        required=True,
        metavar="FILE",
        help="Path to the raw input CSV file.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        metavar="FILE",
        help=(
            "Destination path for the cleaned CSV file.  "
            "Defaults to data/processed/<input_stem>_cleaned.csv."
        ),
    )
    parser.add_argument(
        "--log-level",
        type=str,
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        metavar="LEVEL",
        help="Logging verbosity level (default: INFO).",
    )
    parser.add_argument(
        "--report",
        action="store_true",
        default=False,
        help="Print the full quality report to the terminal after processing.",
    )
    return parser


def resolve_output_path(input_path: Path, output_arg: Path | None) -> Path:
    if output_arg is not None:
        return output_arg
    stem = input_path.stem
    return _DEFAULT_OUTPUT_DIR / f"{stem}_cleaned.csv"


def main() -> int:
    parser = build_arg_parser()
    args = parser.parse_args()

    input_path: Path = args.input
    output_path: Path = resolve_output_path(input_path, args.output)
    log_level: str = args.log_level
    show_report: bool = args.report

    if not input_path.exists():
        logger.error("Input file not found: '%s'.", input_path)
        print(f"ERROR: Input file not found: '{input_path}'", file=sys.stderr)
        return 1

    missing_value_config = {
        "phone": "drop",
        "amount": 0,
        "customer_name": "Unknown",
        "transaction_date": "ffill",
    }

    pipeline = PLSNigerianSMBPipeline(
        phone_column="phone",
        amount_column="amount",
        date_column="transaction_date",
        missing_value_config=missing_value_config,
        log_level=log_level,
        log_dir=_DEFAULT_LOG_DIR,
    )

    try:
        cleaned_df, report = pipeline.run(
            input_path=input_path,
            output_path=output_path,
        )
    except Exception as exc:
        logger.error("Pipeline failed with an unexpected error: %s", exc, exc_info=True)
        print(f"ERROR: Pipeline failed — {exc}", file=sys.stderr)
        return 2

    rendered_report = report.render()

    report_log_path = _DEFAULT_LOG_DIR / "quality_report.txt"
    report_log_path.parent.mkdir(parents=True, exist_ok=True)
    report_log_path.write_text(rendered_report, encoding="utf-8")
    logger.info("Quality report saved to '%s'.", report_log_path)

    if show_report:
        print(rendered_report)
    else:
        print(
            f"\nDone. {report.records_after_dedup} records cleaned "
            f"({report.total_records - report.records_after_dedup} duplicate(s) removed).\n"
            f"Output  : {output_path}\n"
            f"Report  : {report_log_path}\n"
            f"Duration: {report.processing_duration_ms:.2f} ms"
        )

    # Display the community edition notice once per successful execution.
    print(_COMMUNITY_NOTICE)

    return 0


if __name__ == "__main__":
    sys.exit(main())
