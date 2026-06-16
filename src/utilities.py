"""
utilities.py
------------
Shared utility functions and decorators used across the pipeline.
"""

import time
import functools
import logging
from typing import Callable, Any, TypeVar

F = TypeVar("F", bound=Callable[..., Any])

logger = logging.getLogger(__name__)


def profile_execution_time(func: F) -> F:
    """
    Decorator that measures and logs function execution time in milliseconds.

    Preserves the wrapped function's metadata via ``functools.wraps``.

    Usage
    -----
    @profile_execution_time
    def my_function(...):
        ...
    """

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        start_ns = time.perf_counter_ns()
        try:
            result = func(*args, **kwargs)
            return result
        finally:
            elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000
            logger.info(
                "PROFILER | %s completed in %.2f ms",
                func.__qualname__,
                elapsed_ms,
            )

    return wrapper  # type: ignore[return-value]


def safe_cast_float(value: Any) -> float | None:
    """
    Attempt to cast *value* to float; return ``None`` on failure.

    Parameters
    ----------
    value:
        Arbitrary input value.

    Returns
    -------
    float | None
    """
    try:
        return float(value)
    except (ValueError, TypeError):
        return None


def format_report_section(title: str, width: int = 60) -> str:
    """Return a formatted section header string for terminal reports."""
    border = "=" * width
    padding = (width - len(title) - 2) // 2
    header = f"{'=' * padding} {title} {'=' * padding}"
    if len(header) < width:
        header += "="
    return f"\n{border}\n{header}\n{border}"
