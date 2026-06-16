"""
test_pipeline.py
----------------
Unit and integration tests for the PLS Nigerian SMB Data Sanitizer
(Community Edition).

The TestLargeDatasetProcessing suite is available in the Pro Edition only,
as it depends on the dataset generator tool (tools/generate_messy_dataset.py)
which is not included in this release.

Run with:
    python -m unittest tests/test_pipeline.py -v
or:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import numpy as np

from src.sanitizers import (
    PhoneNumberSanitizer,
    CurrencySanitizer,
    DateSanitizer,
)
from src.validators import (
    PhoneValidator,
    DateValidator,
    CurrencyValidator,
    DuplicateValidator,
)
from src.pipeline import PLSNigerianSMBPipeline
from src.utilities import profile_execution_time


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _phone_series(values: list) -> pd.Series:
    return pd.Series(values, name="phone")


def _amount_series(values: list) -> pd.Series:
    return pd.Series(values, name="amount")


def _date_series(values: list) -> pd.Series:
    return pd.Series(values, name="transaction_date")


# ---------------------------------------------------------------------------
# Phone number sanitizer
# ---------------------------------------------------------------------------

class TestPhoneNumberSanitizer(unittest.TestCase):

    def setUp(self) -> None:
        self.san = PhoneNumberSanitizer()

    def _run(self, values: list) -> list:
        return self.san.sanitize(_phone_series(values)).tolist()

    def test_standard_11_digit(self) -> None:
        self.assertEqual(self._run(["08031234567"])[0], "+2348031234567")

    def test_10_digit_no_leading_zero(self) -> None:
        self.assertEqual(self._run(["8031234567"])[0], "+2348031234567")

    def test_country_code_without_plus(self) -> None:
        self.assertEqual(self._run(["2348031234567"])[0], "+2348031234567")

    def test_country_code_with_plus(self) -> None:
        self.assertEqual(self._run(["+2348031234567"])[0], "+2348031234567")

    def test_spaces(self) -> None:
        self.assertEqual(self._run(["0803 123 4567"])[0], "+2348031234567")

    def test_hyphens(self) -> None:
        self.assertEqual(self._run(["0803-123-4567"])[0], "+2348031234567")

    def test_brackets(self) -> None:
        self.assertEqual(self._run(["(0803)1234567"])[0], "+2348031234567")

    def test_float_artefact(self) -> None:
        self.assertEqual(self._run(["8031234567.0"])[0], "+2348031234567")

    def test_too_short_becomes_nan(self) -> None:
        self.assertTrue(pd.isna(self._run(["12345"])[0]))

    def test_garbage_becomes_nan(self) -> None:
        self.assertTrue(pd.isna(self._run(["invalid_number"])[0]))

    def test_null_becomes_nan(self) -> None:
        self.assertTrue(pd.isna(self._run([None])[0]))

    def test_empty_string_becomes_nan(self) -> None:
        self.assertTrue(pd.isna(self._run([""])[0]))

    def test_invalid_prefix_becomes_nan(self) -> None:
        # 05041234567 -> local prefix digit is '5', not in 7/8/9 -> invalid.
        self.assertTrue(pd.isna(self._run(["05041234567"])[0]))

    def test_mixed_batch(self) -> None:
        inputs = [
            "08031234567",
            "+2348051234567",
            "invalid",
            None,
            "0705 123 4567",
        ]
        results = self._run(inputs)
        self.assertEqual(results[0], "+2348031234567")
        self.assertEqual(results[1], "+2348051234567")
        self.assertTrue(pd.isna(results[2]))
        self.assertTrue(pd.isna(results[3]))
        self.assertEqual(results[4], "+2347051234567")

    def test_output_series_name_preserved(self) -> None:
        series = pd.Series(["08031234567"], name="phone")
        self.assertEqual(self.san.sanitize(series).name, "phone")

    def test_all_valid_batch(self) -> None:
        phones = [
            "08031234567", "08051234568", "07041234569",
            "09011234570", "08071234571",
        ]
        results = self._run(phones)
        self.assertTrue(all(r.startswith("+234") for r in results))

    def test_all_invalid_batch(self) -> None:
        phones = ["abc", "000", "", None, "12345"]
        results = self._run(phones)
        self.assertTrue(all(pd.isna(r) for r in results))


# ---------------------------------------------------------------------------
# Currency sanitizer
# ---------------------------------------------------------------------------

class TestCurrencySanitizer(unittest.TestCase):

    def setUp(self) -> None:
        self.san = CurrencySanitizer()

    def _run(self, values: list) -> list:
        return self.san.sanitize(_amount_series(values)).tolist()

    def test_naira_symbol(self) -> None:
        self.assertAlmostEqual(self._run(["₦1,500,000.00"])[0], 1_500_000.0)

    def test_ngn_prefix(self) -> None:
        self.assertAlmostEqual(self._run(["NGN 45000"])[0], 45_000.0)

    def test_n_prefix(self) -> None:
        self.assertAlmostEqual(self._run(["N1500"])[0], 1_500.0)

    def test_n_prefix_with_space(self) -> None:
        self.assertAlmostEqual(self._run(["N 5500"])[0], 5_500.0)

    def test_parenthesised_negative(self) -> None:
        self.assertAlmostEqual(self._run(["(50,000)"])[0], -50_000.0)

    def test_explicit_negative(self) -> None:
        self.assertAlmostEqual(self._run(["-25000"])[0], -25_000.0)

    def test_ngn_suffix(self) -> None:
        self.assertAlmostEqual(self._run(["45,000 NGN"])[0], 45_000.0)

    def test_plain_integer_string(self) -> None:
        self.assertAlmostEqual(self._run(["100000"])[0], 100_000.0)

    def test_null_becomes_nan(self) -> None:
        self.assertTrue(pd.isna(self._run([None])[0]))

    def test_empty_becomes_nan(self) -> None:
        self.assertTrue(pd.isna(self._run([""])[0]))

    def test_non_numeric_becomes_nan(self) -> None:
        self.assertTrue(pd.isna(self._run(["not-a-number"])[0]))

    def test_corrupted_value_becomes_nan(self) -> None:
        for v in ["CORRUPTED", "##ERROR##", "amount unknown"]:
            with self.subTest(v=v):
                self.assertTrue(pd.isna(self._run([v])[0]))

    def test_output_dtype_float64(self) -> None:
        result = self.san.sanitize(pd.Series(["₦1,000"], name="amount"))
        self.assertEqual(result.dtype, np.float64)

    def test_large_naira_value(self) -> None:
        self.assertAlmostEqual(
            self._run(["₦10,000,000.00"])[0], 10_000_000.0
        )

    def test_zero_value(self) -> None:
        self.assertAlmostEqual(self._run(["₦0"])[0], 0.0)

    def test_negative_naira(self) -> None:
        result = self._run(["-₦4,500"])
        self.assertAlmostEqual(result[0], -4_500.0)


# ---------------------------------------------------------------------------
# Date sanitizer
# ---------------------------------------------------------------------------

class TestDateSanitizer(unittest.TestCase):

    def setUp(self) -> None:
        self.san = DateSanitizer()

    def _run(self, values: list) -> list:
        return self.san.sanitize(_date_series(values)).tolist()

    def test_iso_format(self) -> None:
        self.assertEqual(self._run(["2025-05-12"])[0], "2025-05-12")

    def test_slash_ddmmyyyy(self) -> None:
        self.assertEqual(self._run(["12/05/2025"])[0], "2025-05-12")

    def test_long_month_name_with_comma(self) -> None:
        self.assertEqual(self._run(["May 12, 2025"])[0], "2025-05-12")

    def test_dd_mon_yyyy(self) -> None:
        self.assertEqual(self._run(["12-May-2025"])[0], "2025-05-12")

    def test_null_becomes_nan(self) -> None:
        self.assertTrue(pd.isna(self._run([None])[0]))

    def test_empty_becomes_nan(self) -> None:
        self.assertTrue(pd.isna(self._run([""])[0]))

    def test_garbage_becomes_nan(self) -> None:
        self.assertTrue(pd.isna(self._run(["not-a-date"])[0]))

    def test_impossible_date_becomes_nan(self) -> None:
        self.assertTrue(pd.isna(self._run(["32/13/2026"])[0]))

    def test_not_a_date_string_becomes_nan(self) -> None:
        self.assertTrue(pd.isna(self._run(["NOT_A_DATE"])[0]))

    def test_tbd_becomes_nan(self) -> None:
        self.assertTrue(pd.isna(self._run(["TBD"])[0]))

    def test_mixed_batch_all_same_date(self) -> None:
        inputs = ["12/05/2025", "2025-05-12", "May 12, 2025", "12-May-2025"]
        results = self._run(inputs)
        self.assertTrue(all(r == "2025-05-12" for r in results))

    def test_output_series_name_preserved(self) -> None:
        series = pd.Series(["2025-01-01"], name="transaction_date")
        self.assertEqual(self.san.sanitize(series).name, "transaction_date")

    def test_no_row_by_row_log_on_large_input(self) -> None:
        """DateSanitizer must not raise or produce per-row output at scale."""
        invalid = [f"BAD_DATE_{i}" for i in range(5000)]
        try:
            result = self._run(invalid)
            self.assertTrue(all(pd.isna(r) for r in result))
        except Exception as exc:
            self.fail(
                f"DateSanitizer raised an exception on large invalid input: {exc}"
            )

    def test_large_valid_batch(self) -> None:
        dates = ["2025-01-15"] * 10_000
        results = self._run(dates)
        self.assertTrue(all(r == "2025-01-15" for r in results))

    def test_mixed_valid_and_invalid(self) -> None:
        inputs = ["2025-06-01", "NOT_A_DATE", "01/07/2025", "", None]
        results = self._run(inputs)
        self.assertEqual(results[0], "2025-06-01")
        self.assertTrue(pd.isna(results[1]))
        self.assertEqual(results[2], "2025-07-01")
        self.assertTrue(pd.isna(results[3]))
        self.assertTrue(pd.isna(results[4]))


# ---------------------------------------------------------------------------
# Validators
# ---------------------------------------------------------------------------

class TestPhoneValidator(unittest.TestCase):

    def setUp(self) -> None:
        self.validator = PhoneValidator()

    def test_all_valid(self) -> None:
        series = pd.Series(["+2348031234567", "+2349012345678"], name="phone")
        result = self.validator.validate(series)
        self.assertEqual(result.invalid_count, 0)

    def test_mixed(self) -> None:
        series = pd.Series(["+2348031234567", "invalid", None], name="phone")
        result = self.validator.validate(series)
        self.assertEqual(result.invalid_count, 1)
        self.assertEqual(result.null_count, 1)

    def test_all_invalid(self) -> None:
        series = pd.Series(["bad1", "bad2", "bad3"], name="phone")
        result = self.validator.validate(series)
        self.assertEqual(result.invalid_count, 3)

    def test_all_null(self) -> None:
        series = pd.Series([None, None, None], name="phone")
        result = self.validator.validate(series)
        self.assertEqual(result.null_count, 3)
        self.assertEqual(result.invalid_count, 0)


class TestDuplicateValidator(unittest.TestCase):

    def setUp(self) -> None:
        self.validator = DuplicateValidator()

    def test_duplicates_detected(self) -> None:
        df = pd.DataFrame({"a": [1, 2, 1], "b": ["x", "y", "x"]})
        result = self.validator.validate(df)
        self.assertEqual(result.duplicate_count, 1)

    def test_multiple_duplicates(self) -> None:
        df = pd.DataFrame({"a": [1, 1, 1], "b": ["x", "x", "x"]})
        result = self.validator.validate(df)
        self.assertEqual(result.duplicate_count, 2)

    def test_no_duplicates(self) -> None:
        df = pd.DataFrame({"a": [1, 2, 3]})
        result = self.validator.validate(df)
        self.assertEqual(result.duplicate_count, 0)


class TestCurrencyValidator(unittest.TestCase):

    def setUp(self) -> None:
        self.validator = CurrencyValidator()

    def test_valid_floats_accepted(self) -> None:
        series = pd.Series([1000.0, 5000.0, 250000.0], name="amount")
        result = self.validator.validate(series)
        self.assertEqual(result.null_count, 0)

    def test_nan_counted(self) -> None:
        series = pd.Series([1000.0, np.nan, 5000.0], name="amount")
        result = self.validator.validate(series)
        self.assertEqual(result.null_count, 1)


# ---------------------------------------------------------------------------
# Missing value policy
# ---------------------------------------------------------------------------

class TestMissingValuePolicy(unittest.TestCase):

    _BASE_CSV = textwrap.dedent("""\
        transaction_id,customer_name,phone,amount,transaction_date,transaction_type
        TXN001,Alice,08031234567,₦10000,2025-01-01,credit
        TXN002,,08051234568,₦20000,2025-01-02,debit
        TXN003,Bob,invalid,₦30000,2025-01-03,credit
        TXN004,Carol,08071234569,,2025-01-04,debit
        TXN005,Dave,09011234570,₦50000,,credit
    """)

    def _run_pipeline(
        self,
        config: dict,
        csv_content: str | None = None,
    ) -> pd.DataFrame:
        content = csv_content or self._BASE_CSV
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            inp = tmp / "in.csv"
            out = tmp / "out.csv"
            inp.write_text(content, encoding="utf-8")
            pipeline = PLSNigerianSMBPipeline(
                missing_value_config=config,
                log_level="ERROR",
                log_dir=None,
            )
            df, _ = pipeline.run(input_path=inp, output_path=out)
            return df

    def test_drop_policy_removes_rows(self) -> None:
        df = self._run_pipeline({"phone": "drop"})
        self.assertNotIn("invalid", df["phone"].tolist())

    def test_scalar_fill_applied(self) -> None:
        df = self._run_pipeline({"customer_name": "Unknown"})
        self.assertNotIn(float("nan"), df["customer_name"].tolist())
        self.assertIn("Unknown", df["customer_name"].tolist())

    def test_ffill_propagates_value(self) -> None:
        csv = textwrap.dedent("""\
            transaction_id,customer_name,phone,amount,transaction_date,transaction_type
            TXN001,Alice,08031234567,₦10000,2025-01-01,credit
            TXN002,,08051234568,₦20000,,debit
            TXN003,Bob,08071234569,₦30000,2025-01-03,credit
        """)
        df = self._run_pipeline(
            {"transaction_date": "ffill", "customer_name": "Unknown"},
            csv_content=csv,
        )
        self.assertFalse(df["transaction_date"].isna().any())


# ---------------------------------------------------------------------------
# End-to-end integration tests
# ---------------------------------------------------------------------------

class TestPipelineEndToEnd(unittest.TestCase):

    _CSV = textwrap.dedent("""\
        transaction_id,customer_name,phone,amount,transaction_date,transaction_type
        TXN001,Emeka Okafor,08031234567,₦50000,12/05/2025,credit
        TXN002,Ngozi Adeyemi,+2347051234567,"NGN 30,000",2025-06-01,debit
        TXN003,,invalid_phone,(15000),May 03 2025,credit
        TXN001,Emeka Okafor,08031234567,₦50000,12/05/2025,credit
        TXN004,Fatima Bello,09021234567,N8500,2025-07-22,debit
    """)

    def test_pipeline_removes_duplicates(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            inp, out = tmp / "in.csv", tmp / "out.csv"
            inp.write_text(self._CSV, encoding="utf-8")
            pipeline = PLSNigerianSMBPipeline(log_level="ERROR", log_dir=None)
            _, report = pipeline.run(input_path=inp, output_path=out)
            self.assertLess(report.records_after_dedup, report.total_records)

    def test_cleaned_csv_created(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            inp, out = tmp / "in.csv", tmp / "out.csv"
            inp.write_text(self._CSV, encoding="utf-8")
            pipeline = PLSNigerianSMBPipeline(log_level="ERROR", log_dir=None)
            pipeline.run(input_path=inp, output_path=out)
            self.assertTrue(out.exists())

    def test_phones_are_e164(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            inp, out = tmp / "in.csv", tmp / "out.csv"
            inp.write_text(self._CSV, encoding="utf-8")
            pipeline = PLSNigerianSMBPipeline(log_level="ERROR", log_dir=None)
            df, _ = pipeline.run(input_path=inp, output_path=out)
            phones = df["phone"].dropna().tolist()
            for p in phones:
                self.assertTrue(
                    p.startswith("+234"),
                    f"Phone not normalised: {p}",
                )

    def test_amount_is_float64(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            inp, out = tmp / "in.csv", tmp / "out.csv"
            inp.write_text(self._CSV, encoding="utf-8")
            pipeline = PLSNigerianSMBPipeline(log_level="ERROR", log_dir=None)
            df, _ = pipeline.run(input_path=inp, output_path=out)
            self.assertTrue(pd.api.types.is_float_dtype(df["amount"]))

    def test_quality_report_populated(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            inp, out = tmp / "in.csv", tmp / "out.csv"
            inp.write_text(self._CSV, encoding="utf-8")
            pipeline = PLSNigerianSMBPipeline(log_level="ERROR", log_dir=None)
            _, report = pipeline.run(input_path=inp, output_path=out)
            self.assertGreater(report.total_records, 0)
            self.assertGreater(report.processing_duration_ms, 0)


# ---------------------------------------------------------------------------
# Utilities / decorator
# ---------------------------------------------------------------------------

class TestProfileExecutionTimeDecorator(unittest.TestCase):

    def test_metadata_preserved(self) -> None:
        @profile_execution_time
        def my_function(x: int) -> int:
            """Sample docstring."""
            return x * 2

        self.assertEqual(my_function.__name__, "my_function")
        self.assertEqual(my_function.__doc__, "Sample docstring.")

    def test_correct_return_value(self) -> None:
        @profile_execution_time
        def add(a: int, b: int) -> int:
            return a + b

        self.assertEqual(add(3, 4), 7)

    def test_exception_propagated(self) -> None:
        @profile_execution_time
        def explode() -> None:
            raise ValueError("intentional")

        with self.assertRaises(ValueError):
            explode()


if __name__ == "__main__":
    unittest.main(verbosity=2)
