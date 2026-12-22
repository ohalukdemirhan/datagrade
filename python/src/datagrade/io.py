"""Reading files the way the R package reads them.

pandas and R disagree on what an empty cell in a text column is: pandas reads
it as missing, R's read.csv() keeps it as the empty string. The difference
decides whether the cell counts against completeness or against false
completeness, so the reader here follows R. A cell is missing when it says
``NA``; an empty cell is missing only in a column that turns out to be numeric
or logical, exactly as ``type.convert()`` decides.
"""

from __future__ import annotations

import os
import re

import numpy as np
import pandas as pd

_NUMBER = re.compile(r"^\s*[+-]?(?:(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?|0[xX][0-9a-fA-F]+|Inf|NaN)\s*$")
_TRUE = {"T", "TRUE", "true", "True"}
_FALSE = {"F", "FALSE", "false", "False"}


def convert_column(values: pd.Series) -> pd.Series:
    """R's type.convert(as.is = TRUE) on one column of strings."""
    na = values == "NA"
    blank = values.str.strip() == ""
    probe = values[~na & ~blank]
    if probe.empty:
        return pd.Series(pd.array([pd.NA] * len(values), dtype="boolean"), index=values.index)
    if probe.isin(_TRUE | _FALSE).all():
        out = pd.Series(pd.NA, index=values.index, dtype="boolean")
        out[values.isin(_TRUE)] = True
        out[values.isin(_FALSE)] = False
        return out
    if probe.map(lambda v: bool(_NUMBER.match(v))).all():
        def num(v: str) -> float:
            v = v.strip()
            if v.lower().lstrip("+-").startswith("0x"):
                sign = -1 if v.startswith("-") else 1
                return sign * float(int(v.lstrip("+-"), 16))
            if v.lstrip("+-") == "Inf":
                return -np.inf if v.startswith("-") else np.inf
            return float(v)
        keep = ~(na | blank)
        out = pd.Series([num(v) if k else np.nan for v, k in zip(values, keep)], index=values.index)
        out = out.astype(float)
        finite = out[np.isfinite(out)]
        if not out.isna().any() and len(finite) == len(out) and (finite == np.trunc(finite)).all() \
                and (np.abs(finite) < 2**31).all():
            return out.astype("int64")
        return out
    return values.where(~na, np.nan).astype(object)


def read_table(path: str | os.PathLike) -> pd.DataFrame:
    """Read a .csv, .tsv, .txt, .xls, .xlsx or .parquet file."""
    path = os.fspath(path)
    if not os.path.exists(path):
        raise FileNotFoundError(f"File not found: {path}")
    ext = os.path.splitext(path)[1].lower().lstrip(".")
    if ext in ("xls", "xlsx"):
        return pd.read_excel(path)
    if ext == "parquet":
        return pd.read_parquet(path)
    if ext in ("csv", "tsv", "txt"):
        raw = pd.read_csv(path, sep="\t" if ext == "tsv" else ",", dtype=str,
                          keep_default_na=False, na_filter=False)
        return pd.DataFrame({c: convert_column(raw[c]) for c in raw.columns})
    raise ValueError(f"Unsupported format '{ext}'. Use .csv, .tsv, .txt, .xls, .xlsx or .parquet.")
