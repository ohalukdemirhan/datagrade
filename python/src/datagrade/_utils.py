"""Column predicates and small numeric helpers shared by every module.

The R package distinguishes character, factor, logical, numeric and date
columns. The same five kinds are recognised here from pandas dtypes so that a
data set gets the same treatment whichever implementation reads it.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
from pandas.api import types as pdt


def is_logical(s: pd.Series) -> bool:
    return pdt.is_bool_dtype(s.dtype)


def is_numeric(s: pd.Series) -> bool:
    # R's is.numeric() is FALSE for logicals, and so is this.
    return pdt.is_numeric_dtype(s.dtype) and not pdt.is_bool_dtype(s.dtype)


def is_date(s: pd.Series) -> bool:
    return pdt.is_datetime64_any_dtype(s.dtype)


def is_factor(s: pd.Series) -> bool:
    return isinstance(s.dtype, pd.CategoricalDtype)


def is_character(s: pd.Series) -> bool:
    if is_factor(s):
        return False
    return pdt.is_object_dtype(s.dtype) or pdt.is_string_dtype(s.dtype)


def numeric_cols(data: pd.DataFrame) -> list[str]:
    return [c for c in data.columns if is_numeric(data[c])]


def date_cols(data: pd.DataFrame) -> list[str]:
    return [c for c in data.columns if is_date(data[c])]


def chr_cols(data: pd.DataFrame) -> list[str]:
    """Text columns: character and categorical, as in the R package."""
    return [c for c in data.columns if is_character(data[c]) or is_factor(data[c])]


def as_float(s: pd.Series) -> np.ndarray:
    """A float array with missing values as NaN, whatever the nullable dtype."""
    return pd.to_numeric(s, errors="coerce").to_numpy(dtype=float, na_value=np.nan)


def date_days(s: pd.Series) -> np.ndarray:
    """Whole days since 1970-01-01 (UTC), NaN where missing.

    R's as.Date() on a date-time keeps the UTC calendar day, which is what the
    currentness measures compare against.
    """
    if getattr(s.dt, "tz", None) is not None:
        s = s.dt.tz_convert("UTC").dt.tz_localize(None)
    secs = s.astype("datetime64[s]").to_numpy().astype("int64").astype(float)
    secs[s.isna().to_numpy()] = np.nan
    return np.floor(secs / 86400.0)


def numeric_matrix(data: pd.DataFrame, drop_constant: bool = True) -> pd.DataFrame:
    """The numeric columns as floats, without zero-variance or all-NA columns.

    Those columns are the source of most NaN propagation downstream, so they are
    removed once here rather than at every call site.
    """
    cols = numeric_cols(data)
    m = pd.DataFrame({c: as_float(data[c]) for c in cols}, index=data.index)
    if drop_constant and cols:
        keep = []
        for c in cols:
            v = m[c].to_numpy()
            finite = v[np.isfinite(v)]
            if finite.size > 1 and np.var(finite, ddof=1) > 0:
                keep.append(c)
        m = m[keep]
    return m


def subsample(data, n, seed: int = 1):
    """A deterministic row subsample, so repeated runs give the same answer."""
    total = len(data)
    if n is None or n <= 0 or total <= n:
        return data
    idx = np.sort(np.random.default_rng(seed).choice(total, size=int(n), replace=False))
    if isinstance(data, (pd.DataFrame, pd.Series)):
        return data.iloc[idx]
    return np.asarray(data)[idx]


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def as_pct(score: float) -> float:
    return float("nan") if score is None or math.isnan(score) else round(score * 100, 1)


def is_na(x) -> bool:
    return x is None or (isinstance(x, float) and math.isnan(x))


def score_band(score) -> str:
    """The band name printed next to every score, never colour alone."""
    if is_na(score):
        return "not applicable"
    if score >= 0.9:
        return "good"
    if score >= 0.7:
        return "warning"
    if score >= 0.5:
        return "serious"
    return "critical"


def r_character(values) -> list[str]:
    """Values as R's as.character() writes them: 5 not 5.0, 15 significant digits."""
    out = []
    for v in values:
        if isinstance(v, (float, np.floating)):
            if math.isinf(v):
                out.append("Inf" if v > 0 else "-Inf")
            else:
                out.append(format(float(v), ".15g"))
        elif isinstance(v, (bool, np.bool_)):
            out.append("TRUE" if v else "FALSE")
        else:
            out.append(str(v))
    return out
