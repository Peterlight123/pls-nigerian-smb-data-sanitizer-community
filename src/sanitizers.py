"""
sanitizers.py
-------------
Dedicated sanitizer classes for each data domain:

  - PhoneNumberSanitizer   : normalises Nigerian phone numbers to +234XXXXXXXXXX
  - CurrencySanitizer      : strips symbols and converts to float64
  - DateSanitizer          : parses mixed date formats into YYYY-MM-DD strings
"""

from __future__ import annotations

import re
import logging
import warnings
from abc import ABC, abstractmethod
from typing import Any

import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)


class BaseSanitizer(ABC):
    """Abstract base class that all sanitizer implementations must extend."""

    @abstractmethod
    def sanitize(self, series: pd.Series) -> pd.Series:
        """
        Apply sanitization logic to *series* and return a cleaned copy.

        Parameters
        ----------
        series:
            Raw input column.

        Returns
        -------
        pd.Series
            Cleaned column with the same index as *series*.
        """


# ---------------------------------------------------------------------------
# Phone Number Sanitizer
# ---------------------------------------------------------------------------

_PHONE_CLEAN_RE = re.compile(r"[\s\-\(\)\+]")


def _normalize_single_phone(raw: Any) -> str | float:
    """
    Normalize a single phone value to ``+234XXXXXXXXXX``.

    Returns ``float('nan')`` when the value cannot be mapped to a valid
    Nigerian mobile number.
    """
    if pd.isna(raw):
        return float("nan")

    value = str(raw).strip()

    # Remove trailing ".0" that appears when numbers are read as floats.
    value = re.sub(r"\.0$", "", value)

    # Strip all formatting characters.
    value = _PHONE_CLEAN_RE.sub("", value)

    # Remove any remaining non-digit characters.
    value = re.sub(r"[^\d]", "", value)

    if not value:
        return float("nan")

    # --- Normalise to 234XXXXXXXXXX (without '+') ---

    if value.startswith("234") and len(value) == 13:
        digits = value
    elif value.startswith("0") and len(value) == 11:
        digits = "234" + value[1:]
    elif len(value) == 10 and value[0] in "789":
        digits = "234" + value
    else:
        return float("nan")

    # Validate that the local segment starts with a valid Nigerian prefix.
    if digits[3] not in "789":
        return float("nan")

    if len(digits) != 13:
        return float("nan")

    return f"+{digits}"


class PhoneNumberSanitizer(BaseSanitizer):
    """
    Normalises Nigerian phone numbers to the canonical E.164 format:
    ``+234XXXXXXXXXX``.

    Handles:
      - 08031234567
      - 8031234567
      - 2348031234567
      - +2348031234567
      - Numbers with spaces, brackets, or hyphens
      - Numbers ending in ``.0`` (float artefacts)
    """

    def sanitize(self, series: pd.Series) -> pd.Series:
        logger.info(
            "PhoneNumberSanitizer: processing %d records in '%s'.",
            len(series),
            series.name,
        )
        original_null_count = int(series.isna().sum())
        cleaned = series.map(_normalize_single_phone)
        invalid = int(cleaned.isna().sum()) - original_null_count
        logger.info(
            "PhoneNumberSanitizer completed. Invalid phone numbers detected: %s",
            f"{max(invalid, 0):,}",
        )
        return cleaned.rename(series.name)


# ---------------------------------------------------------------------------
# Currency Sanitizer
# ---------------------------------------------------------------------------

# Matches the Naira symbol (₦), NGN text, and the standalone "N" prefix.
# NGN is matched before the single-N rule to avoid partial matches.
# N(?=\s*\d) strips the N prefix only when followed by optional whitespace
# then a digit, avoiding false matches against word-initial N in other text.
_CURRENCY_SYMBOL_RE = re.compile(
    r"₦|NGN|N(?=\s*\d)",
    flags=re.IGNORECASE,
)
_WHITESPACE_RE = re.compile(r"\s+")
_COMMA_RE = re.compile(r",")
_PAREN_RE = re.compile(r"^\((.+)\)$")  # (50,000) → negative


def _clean_single_currency(raw: Any) -> float:
    """
    Clean a single currency value and return a float.

    Returns ``float('nan')`` on failure.
    """
    if pd.isna(raw):
        return float("nan")

    value = str(raw).strip()

    # Handle parenthesised negatives like (50,000).
    paren_match = _PAREN_RE.match(value)
    is_negative = paren_match is not None
    if paren_match:
        value = paren_match.group(1)

    value = _CURRENCY_SYMBOL_RE.sub("", value)
    value = _COMMA_RE.sub("", value)
    value = _WHITESPACE_RE.sub("", value)

    if not value:
        return float("nan")

    try:
        result = float(value)
        return -abs(result) if is_negative else result
    except ValueError:
        return float("nan")


class CurrencySanitizer(BaseSanitizer):
    """
    High-performance currency sanitation engine.

    Processes values such as::

        ₦1,500,000.00
        NGN 45000
        N1500
        (50,000)
        -25000
        45,000 NGN

    Outputs a ``float64`` Series.
    """

    def sanitize(self, series: pd.Series) -> pd.Series:
        logger.info(
            "CurrencySanitizer: processing %d records in '%s'.",
            len(series),
            series.name,
        )
        original_null_count = int(series.isna().sum())
        cleaned = series.map(_clean_single_currency).astype("float64")
        failures = int(cleaned.isna().sum()) - original_null_count
        logger.info(
            "CurrencySanitizer completed. Conversion failures detected: %s",
            f"{max(failures, 0):,}",
        )
        return cleaned.rename(series.name)


# ---------------------------------------------------------------------------
# Date Sanitizer — fully vectorized, no row-by-row output
# ---------------------------------------------------------------------------

_DATE_FORMATS = [
    "%Y-%m-%d",
    "%d/%m/%Y",
    "%m/%d/%Y",
    "%B %d, %Y",
    "%d-%b-%Y",
    "%d-%B-%Y",
    "%Y/%m/%d",
    "%d.%m.%Y",
    "%B %d %Y",
    "%d %B %Y",
]


class DateSanitizer(BaseSanitizer):
    """
    Mixed-format date standardisation engine.

    Converts values in any of the following formats to ``YYYY-MM-DD``::

        12/05/2025
        2025-05-12
        May 12, 2025
        12-May-2025

    Uses fully vectorized pandas operations.  Invalid dates produce ``NaN``
    and are counted internally; a single summary line is logged when
    processing is complete.  No row-by-row warning messages are emitted.
    """

    def sanitize(self, series: pd.Series) -> pd.Series:
        logger.info(
            "DateSanitizer: processing %d records in '%s'.",
            len(series),
            series.name,
        )
        original_null_count = int(series.isna().sum())

        # Accumulate successfully parsed datetimes.  Start with all-NaT.
        result = pd.Series(
            pd.NaT, index=series.index, dtype="datetime64[ns]"
        )

        # Try each known format in priority order.  For each pass, operate
        # only on rows that have not yet been successfully resolved.
        for fmt in _DATE_FORMATS:
            unresolved_mask = result.isna() & series.notna()
            if not unresolved_mask.any():
                break
            parsed = pd.to_datetime(
                series[unresolved_mask], format=fmt, errors="coerce"
            )
            succeeded_idx = parsed.dropna().index
            if len(succeeded_idx):
                result.loc[succeeded_idx] = parsed.loc[succeeded_idx]

        # Final fallback: let pandas attempt inference on anything still unresolved.
        # Suppress the UserWarning about per-element dateutil parsing — this is
        # intentional behaviour for the catch-all pass and the warning would
        # flood the terminal on large datasets.
        still_unresolved = result.isna() & series.notna()
        if still_unresolved.any():
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                fallback = pd.to_datetime(
                    series[still_unresolved], errors="coerce", dayfirst=True
                )
            succeeded_idx = fallback.dropna().index
            if len(succeeded_idx):
                result.loc[succeeded_idx] = fallback.loc[succeeded_idx]

        # Convert resolved datetime objects to ISO string; leave the rest NaN.
        output = pd.Series(np.nan, index=series.index, dtype=object)
        valid_mask = result.notna()
        if valid_mask.any():
            output.loc[valid_mask] = result.loc[valid_mask].dt.strftime(
                "%Y-%m-%d"
            )

        # Single summary log — no per-row messages.
        new_failures = int(output.isna().sum()) - original_null_count
        logger.info(
            "DateSanitizer completed. Invalid dates detected: %s",
            f"{max(new_failures, 0):,}",
        )
        return output.rename(series.name)
