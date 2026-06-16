"""
validators.py
-------------
Data validation classes that inspect cleaned data and collect quality metrics.
Each validator operates on a pandas Series or DataFrame and returns a
``ValidationResult`` describing what was found.
"""

from __future__ import annotations

import re
import logging
from dataclasses import dataclass, field
from typing import Sequence

import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)

NIGERIAN_PHONE_PATTERN = re.compile(r"^\+234[789]\d{9}$")
ISO_DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@dataclass
class ValidationResult:
    """Holds the outcome of a single validation pass."""

    field_name: str
    total_records: int = 0
    null_count: int = 0
    invalid_count: int = 0
    duplicate_count: int = 0
    issues: list[str] = field(default_factory=list)

    @property
    def valid_count(self) -> int:
        return self.total_records - self.null_count - self.invalid_count

    def summary(self) -> str:
        lines = [
            f"Field          : {self.field_name}",
            f"Total records  : {self.total_records}",
            f"Valid          : {self.valid_count}",
            f"Null / missing : {self.null_count}",
            f"Invalid        : {self.invalid_count}",
            f"Duplicates     : {self.duplicate_count}",
        ]
        if self.issues:
            lines.append("Sample issues  : " + " | ".join(self.issues[:3]))
        return "\n".join(lines)


class PhoneValidator:
    """Validates that phone numbers conform to the +234XXXXXXXXXX format."""

    def validate(self, series: pd.Series) -> ValidationResult:
        result = ValidationResult(field_name=series.name or "phone")
        result.total_records = len(series)
        result.null_count = int(series.isna().sum())

        non_null = series.dropna().astype(str)
        invalid_mask = ~non_null.str.match(NIGERIAN_PHONE_PATTERN)
        invalid_values = non_null[invalid_mask]

        result.invalid_count = len(invalid_values)
        result.issues = invalid_values.head(5).tolist()

        if result.invalid_count:
            logger.warning(
                "PhoneValidator: %d invalid phone number(s) detected in '%s'.",
                result.invalid_count,
                series.name,
            )
        return result


class DateValidator:
    """Validates that date values conform to the YYYY-MM-DD ISO format."""

    def validate(self, series: pd.Series) -> ValidationResult:
        result = ValidationResult(field_name=series.name or "date")
        result.total_records = len(series)
        result.null_count = int(series.isna().sum())

        non_null = series.dropna().astype(str)
        invalid_mask = ~non_null.str.match(ISO_DATE_PATTERN)
        invalid_values = non_null[invalid_mask]

        result.invalid_count = len(invalid_values)
        result.issues = invalid_values.head(5).tolist()

        if result.invalid_count:
            logger.warning(
                "DateValidator: %d invalid date(s) detected in '%s'.",
                result.invalid_count,
                series.name,
            )
        return result


class CurrencyValidator:
    """Validates that currency columns contain finite numeric values."""

    def validate(self, series: pd.Series) -> ValidationResult:
        result = ValidationResult(field_name=series.name or "currency")
        result.total_records = len(series)

        numeric = pd.to_numeric(series, errors="coerce")
        result.null_count = int(numeric.isna().sum())

        inf_count = int(np.isinf(numeric.dropna()).sum())
        result.invalid_count = inf_count

        if result.null_count:
            logger.warning(
                "CurrencyValidator: %d non-numeric / NaN value(s) in '%s'.",
                result.null_count,
                series.name,
            )
        return result


class DuplicateValidator:
    """Detects fully duplicated rows across a DataFrame."""

    def validate(self, df: pd.DataFrame) -> ValidationResult:
        result = ValidationResult(field_name="row_duplicates")
        result.total_records = len(df)
        dup_mask = df.duplicated(keep="first")
        result.duplicate_count = int(dup_mask.sum())

        if result.duplicate_count:
            logger.warning(
                "DuplicateValidator: %d duplicate row(s) found.",
                result.duplicate_count,
            )
        return result
