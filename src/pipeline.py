"""
pipeline.py
-----------
Central orchestration class for the PLS Nigerian SMB Data Sanitizer.

``PLSNigerianSMBPipeline`` drives the full end-to-end flow:
  1. Multi-encoding data ingestion
  2. Duplicate removal
  3. Field-level sanitization (phone, currency, date)
  4. Structural compliance (missing-value handling)
  5. Post-clean validation
  6. Quality report generation
  7. Processed data export
"""

from __future__ import annotations

import time
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd
import numpy as np

from .logger import get_logger
from .sanitizers import PhoneNumberSanitizer, CurrencySanitizer, DateSanitizer
from .validators import (
    PhoneValidator,
    DateValidator,
    CurrencyValidator,
    DuplicateValidator,
    ValidationResult,
)
from .utilities import profile_execution_time, format_report_section

_INGESTION_ENCODINGS = ("utf-8", "latin-1", "cp1252")


@dataclass
class QualityReport:
    """Aggregated quality metrics produced after a pipeline run."""

    total_records: int = 0
    records_after_dedup: int = 0
    phone_validation: ValidationResult | None = None
    date_validation: ValidationResult | None = None
    currency_validation: ValidationResult | None = None
    duplicate_validation: ValidationResult | None = None
    missing_per_column: dict[str, int] = field(default_factory=dict)
    processing_duration_ms: float = 0.0

    def render(self) -> str:
        lines: list[str] = []
        lines.append(format_report_section("PLS NIGERIAN SMB DATA SANITIZER — QUALITY REPORT"))
        lines.append(f"\n  Total records ingested      : {self.total_records}")
        lines.append(f"  Records after deduplication : {self.records_after_dedup}")
        lines.append(f"  Processing duration         : {self.processing_duration_ms:.2f} ms\n")

        lines.append(format_report_section("Missing Values per Column"))
        for col, cnt in self.missing_per_column.items():
            lines.append(f"  {col:<30}: {cnt}")

        if self.duplicate_validation:
            lines.append(format_report_section("Duplicate Rows"))
            lines.append(f"\n{self.duplicate_validation.summary()}")

        if self.phone_validation:
            lines.append(format_report_section("Phone Number Validation"))
            lines.append(f"\n{self.phone_validation.summary()}")

        if self.date_validation:
            lines.append(format_report_section("Date Validation"))
            lines.append(f"\n{self.date_validation.summary()}")

        if self.currency_validation:
            lines.append(format_report_section("Currency Validation"))
            lines.append(f"\n{self.currency_validation.summary()}")

        lines.append("\n" + "=" * 60 + "\n")
        return "\n".join(lines)


class PLSNigerianSMBPipeline:
    """
    Orchestrates the full data sanitization pipeline.

    Parameters
    ----------
    phone_column:
        Name of the column containing raw phone numbers.
    amount_column:
        Name of the column containing raw currency amounts.
    date_column:
        Name of the column containing raw transaction dates.
    missing_value_config:
        Mapping of ``{column_name: strategy}``.  Strategy may be:
        - ``"drop"``  — drop rows where this column is null.
        - ``"ffill"`` — forward-fill nulls.
        - ``"bfill"`` — backward-fill nulls.
        - Any scalar — replace nulls with that value.
    log_level:
        Logging verbosity (DEBUG, INFO, WARNING, ERROR).
    log_dir:
        Directory for the timestamped log file.
    """

    def __init__(
        self,
        phone_column: str = "phone",
        amount_column: str = "amount",
        date_column: str = "transaction_date",
        missing_value_config: dict[str, Any] | None = None,
        log_level: str = "INFO",
        log_dir: Path | None = None,
    ) -> None:
        self.phone_column = phone_column
        self.amount_column = amount_column
        self.date_column = date_column
        self.missing_value_config: dict[str, Any] = missing_value_config or {
            phone_column: "drop",
            amount_column: 0,
            "customer_name": "Unknown",
            date_column: "ffill",
        }
        self.log_dir = log_dir
        self.logger = get_logger(
            __name__, log_level=log_level, log_dir=log_dir
        )

        self._phone_sanitizer = PhoneNumberSanitizer()
        self._currency_sanitizer = CurrencySanitizer()
        self._date_sanitizer = DateSanitizer()

        self._phone_validator = PhoneValidator()
        self._date_validator = DateValidator()
        self._currency_validator = CurrencyValidator()
        self._dup_validator = DuplicateValidator()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    @profile_execution_time
    def run(
        self,
        input_path: Path,
        output_path: Path | None = None,
    ) -> tuple[pd.DataFrame, QualityReport]:
        """
        Execute the full sanitization pipeline.

        Parameters
        ----------
        input_path:
            Path to the raw CSV file.
        output_path:
            Destination for the cleaned CSV.  When *None* the cleaned data
            is not persisted to disk.

        Returns
        -------
        tuple[pd.DataFrame, QualityReport]
            The cleaned DataFrame and a populated ``QualityReport``.
        """
        start_ms = time.perf_counter_ns() / 1_000_000
        report = QualityReport()

        self.logger.info("Pipeline starting.  Input: %s", input_path)

        df = self._ingest(input_path)
        report.total_records = len(df)

        df = self._remove_duplicates(df)
        report.records_after_dedup = len(df)
        report.duplicate_validation = self._dup_validator.validate(
            df.iloc[: report.total_records]  # validate on original size snapshot
        )

        df = self._sanitize_fields(df)
        df = self._apply_missing_value_policy(df)

        report.missing_per_column = {
            col: int(df[col].isna().sum()) for col in df.columns
        }
        report.phone_validation = (
            self._phone_validator.validate(df[self.phone_column])
            if self.phone_column in df.columns
            else None
        )
        report.date_validation = (
            self._date_validator.validate(df[self.date_column])
            if self.date_column in df.columns
            else None
        )
        report.currency_validation = (
            self._currency_validator.validate(df[self.amount_column])
            if self.amount_column in df.columns
            else None
        )

        if output_path is not None:
            self._export(df, output_path)

        report.processing_duration_ms = (
            time.perf_counter_ns() / 1_000_000 - start_ms
        )
        self.logger.info(
            "Pipeline complete in %.2f ms.  Output: %s",
            report.processing_duration_ms,
            output_path or "not saved",
        )
        return df, report

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _ingest(self, path: Path) -> pd.DataFrame:
        """
        Load a CSV file, attempting multiple encodings in sequence.

        Raises
        ------
        RuntimeError
            When all encoding attempts fail.
        """
        self.logger.info("Ingesting data from '%s'.", path)

        last_error: Exception | None = None
        for encoding in _INGESTION_ENCODINGS:
            try:
                df = pd.read_csv(path, encoding=encoding, low_memory=False)
                self.logger.info(
                    "Successfully read %d rows using encoding '%s'.",
                    len(df),
                    encoding,
                )
                return df
            except (UnicodeDecodeError, LookupError) as exc:
                self.logger.warning(
                    "Encoding '%s' failed: %s.  Trying next.", encoding, exc
                )
                last_error = exc

        raise RuntimeError(
            f"Could not read '{path}' with any of the attempted encodings "
            f"({', '.join(_INGESTION_ENCODINGS)}). Last error: {last_error}"
        )

    def _remove_duplicates(self, df: pd.DataFrame) -> pd.DataFrame:
        before = len(df)
        df = df.drop_duplicates(keep="first").reset_index(drop=True)
        removed = before - len(df)
        if removed:
            self.logger.info("Removed %d duplicate row(s).", removed)
        return df

    def _sanitize_fields(self, df: pd.DataFrame) -> pd.DataFrame:
        self.logger.info("Sanitizing fields.")

        if self.phone_column in df.columns:
            df[self.phone_column] = self._phone_sanitizer.sanitize(
                df[self.phone_column]
            )

        if self.amount_column in df.columns:
            df[self.amount_column] = self._currency_sanitizer.sanitize(
                df[self.amount_column]
            )

        if self.date_column in df.columns:
            df[self.date_column] = self._date_sanitizer.sanitize(
                df[self.date_column]
            )

        return df

    def _apply_missing_value_policy(self, df: pd.DataFrame) -> pd.DataFrame:
        """Apply per-column missing-value strategies from the config."""
        self.logger.info("Applying missing-value policies.")

        rows_to_drop: pd.Index = pd.Index([])

        for col, strategy in self.missing_value_config.items():
            if col not in df.columns:
                self.logger.warning(
                    "Missing-value config references unknown column '%s'. Skipping.",
                    col,
                )
                continue

            null_mask = df[col].isna()
            if not null_mask.any():
                continue

            if strategy == "drop":
                rows_to_drop = rows_to_drop.union(df.index[null_mask])
                self.logger.info(
                    "Policy 'drop' staged for %d row(s) in '%s'.",
                    null_mask.sum(),
                    col,
                )
            elif strategy == "ffill":
                df[col] = df[col].ffill()
                self.logger.info("Policy 'ffill' applied to '%s'.", col)
            elif strategy == "bfill":
                df[col] = df[col].bfill()
                self.logger.info("Policy 'bfill' applied to '%s'.", col)
            else:
                df[col] = df[col].fillna(strategy)
                self.logger.info(
                    "Policy 'fill with %r' applied to '%s'.", strategy, col
                )

        if len(rows_to_drop):
            df = df.drop(index=rows_to_drop).reset_index(drop=True)
            self.logger.info(
                "Dropped %d row(s) due to 'drop' policy.", len(rows_to_drop)
            )

        return df

    def _export(self, df: pd.DataFrame, output_path: Path) -> None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(output_path, index=False, encoding="utf-8")
        self.logger.info(
            "Exported %d cleaned records to '%s'.", len(df), output_path
        )
