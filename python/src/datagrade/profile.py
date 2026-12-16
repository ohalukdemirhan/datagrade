"""Column types, text normalisation, date parsing and duplicates."""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

from ._utils import (date_cols, date_days, is_character, is_date, is_factor,
                     is_logical, is_numeric, subsample)


def detect_data_types(data: pd.DataFrame, categorical_max: int = 20) -> dict[str, str]:
    """The semantic type of every column.

    Returns one of ``"ID"``, ``"Numeric"``, ``"Text"``, ``"Date"``,
    ``"Categorical"`` or ``"Logical"`` per column. The uniqueness test comes
    first: an identifier is complete and distinct in every row. A numeric column
    qualifies only when its values are whole numbers, because a continuous
    measurement is distinct in every row by construction.
    """
    n = len(data)
    out = {}
    for name in data.columns:
        col = data[name]
        non_na = col.dropna()
        # A daily series is distinct in every row by construction; not a key.
        if is_date(col):
            out[name] = "Date"
            continue
        if n > 1 and len(non_na) == n and non_na.nunique() == n:
            if is_numeric(col):
                v = non_na.to_numpy(dtype=float)
                looks_like_key = bool(np.isfinite(v).all() and (v == np.trunc(v)).all())
            else:
                looks_like_key = not is_logical(col)
            if looks_like_key:
                out[name] = "ID"
                continue
        if is_logical(col):
            out[name] = "Logical"
        elif is_factor(col):
            out[name] = "Categorical"
        elif is_numeric(col):
            out[name] = "Numeric"
        elif is_character(col):
            out[name] = "Categorical" if non_na.nunique() <= categorical_max else "Text"
        else:
            out[name] = "Categorical"
    return out


def check_unique_identifiers(data: pd.DataFrame) -> list[str]:
    """Columns that could serve as a unique key."""
    return [k for k, v in detect_data_types(data).items() if v == "ID"]


_WS_EDGE = " \t\r\n"
_WS_RUN = re.compile(r"[ \t\n\r\f\v]+")
_PUNCT = re.compile(r"[^\w\s]|_")


def clean_text_columns(data: pd.DataFrame, lowercase: bool = False,
                       strip_punctuation: bool = False) -> pd.DataFrame:
    """Trim whitespace and collapse internal runs of spaces in text columns.

    Nothing here is destructive by default. Punctuation stripping is opt-in and
    keeps Unicode letters and digits.
    """
    data = data.copy()
    for name in data.columns:
        if not is_character(data[name]):
            continue

        def clean(v):
            if not isinstance(v, str):
                return v
            v = _WS_RUN.sub(" ", v.strip(_WS_EDGE))
            if lowercase:
                v = v.lower()
            if strip_punctuation:
                v = _PUNCT.sub("", v)
            return v

        data[name] = data[name].map(clean)
    return data


# The shape a value must have before a format is tried on it: a four-digit
# year in the right place, and only a time of day after the date. Without it
# strptime-style parsing reads "15/01/2024" as year 15 under "%Y/%m/%d".
DATE_FORMATS = {
    "%Y-%m-%d": (r"^\s*(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T].*)?$", "ymd"),
    "%Y/%m/%d": (r"^\s*(\d{4})/(\d{1,2})/(\d{1,2})(?:[ T].*)?$", "ymd"),
    "%d/%m/%Y": (r"^\s*(\d{1,2})/(\d{1,2})/(\d{4})(?:[ T].*)?$", "dmy"),
    "%d-%m-%Y": (r"^\s*(\d{1,2})-(\d{1,2})-(\d{4})(?:[ T].*)?$", "dmy"),
    "%Y-%m-%d %H:%M:%S": (r"^\s*(\d{4})-(\d{1,2})-(\d{1,2}) +\d{1,2}:\d{1,2}:\d{1,2}", "ymd"),
    "%d.%m.%Y": (r"^\s*(\d{1,2})\.(\d{1,2})\.(\d{4})(?:[ T].*)?$", "dmy"),
}


def parse_with_format(values: pd.Series, fmt: str) -> pd.Series:
    """Parse strings to dates with one format; NaT where the value does not fit."""
    rx, order = DATE_FORMATS[fmt]
    parts = values.astype(object).where(values.notna(), "").astype(str).str.extract(rx)
    nums = parts.apply(pd.to_numeric, errors="coerce").to_numpy(dtype=float)
    if order == "ymd":
        y, m, d = nums[:, 0], nums[:, 1], nums[:, 2]
    else:
        d, m, y = nums[:, 0], nums[:, 1], nums[:, 2]
    leap = (y % 4 == 0) & ((y % 100 != 0) | (y % 400 == 0))
    dim = np.array([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31], dtype=float)
    with np.errstate(invalid="ignore"):
        mi = np.where((m >= 1) & (m <= 12), m, 1).astype(int) - 1
        max_day = dim[mi] + ((mi == 1) & leap)
        ok = np.isfinite(y) & (m >= 1) & (m <= 12) & (d >= 1) & (d <= max_day)
    out = np.full(len(values), np.datetime64("NaT", "s"))
    if ok.any():
        iso = [f"{int(a):04d}-{int(b):02d}-{int(c):02d}" for a, b, c in zip(y[ok], m[ok], d[ok])]
        out[ok] = np.array(iso, dtype="datetime64[D]").astype("datetime64[s]")
    return pd.Series(out, index=values.index)


def parse_date_columns(data: pd.DataFrame, min_success: float = 0.9, sample_n: int = 5000):
    """Convert text columns that parse cleanly as dates.

    Returns the converted frame, the names of the converted columns, and for
    each the values that were present but did not fit the column's format.
    Those are format inconsistencies, not missing values.
    """
    data = data.copy()
    converted: list[str] = []
    unparsed: dict[str, dict] = {}
    for name in list(data.columns):
        if not is_character(data[name]):
            continue
        x = data[name]
        present = x.notna().to_numpy()
        text = x.where(x.notna(), "").astype(str)
        blank = present & (text.str.strip() == "").to_numpy()
        probe = subsample(x[present & ~blank], sample_n)
        if len(probe) == 0:
            continue
        for fmt in DATE_FORMATS:
            if parse_with_format(probe, fmt).notna().mean() >= min_success:
                as_date = parse_with_format(x, fmt)
                failed = present & ~blank & as_date.isna().to_numpy()
                if failed.any():
                    unparsed[name] = {
                        "rows": np.flatnonzero(failed),
                        "examples": list(pd.unique(x[failed]))[:5],
                        "format": fmt,
                    }
                data[name] = as_date
                converted.append(name)
                break
    return data, converted, unparsed


def validate_dates(data: pd.DataFrame, stale_years: float = 10,
                   today=None) -> pd.DataFrame:
    """Future and stale dates in every date column."""
    cols = date_cols(data)
    today = pd.Timestamp(today or pd.Timestamp.today()).normalize()
    today_days = (today - pd.Timestamp("1970-01-01")).days
    cutoff = today_days - stale_years * 365.25
    rows = []
    for name in cols:
        days = date_days(data[name])
        days = days[~np.isnan(days)]
        rows.append({
            "column": name,
            "n_future": int((days > today_days).sum()),
            "n_stale": int((days < cutoff).sum()),
            "min": _day_to_date(days.min()) if days.size else pd.NaT,
            "max": _day_to_date(days.max()) if days.size else pd.NaT,
        })
    return pd.DataFrame(rows, columns=["column", "n_future", "n_stale", "min", "max"])


def _day_to_date(d: float):
    return np.datetime64(int(d), "D").astype("datetime64[s]").item().date()


def detect_duplicates(data: pd.DataFrame, columns=None, max_examples: int = 5) -> dict:
    """Count duplicate rows, keeping a small sample rather than every duplicate."""
    target = data if columns is None else data[list(columns)]
    if len(data) == 0:
        dup = np.zeros(0, dtype=bool)
    elif target.shape[1] == 0:
        dup = np.r_[False, np.ones(len(data) - 1, dtype=bool)]
    else:
        dup = target.duplicated(keep="first").to_numpy()
    n = int(dup.sum())
    return {
        "n": n,
        "rate": n / len(data) if len(data) else 0.0,
        "examples": data[dup].head(max_examples),
    }
