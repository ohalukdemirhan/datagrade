"""assess(): one call, one report."""

from __future__ import annotations

import datetime as _dt
import math
import os
import time
from dataclasses import dataclass, field
from typing import Any

import pandas as pd

from ._utils import as_pct, clamp, is_character, score_band
from .io import read_table
from .measures import (CHARACTERISTICS, characteristic_scores, measure_table,
                       overall_score)
from .profile import (clean_text_columns, detect_data_types, detect_duplicates,
                      parse_date_columns, validate_dates)
from .spec import Spec
from .stats import (analyze_correlation, analyze_distribution,
                    analyze_missing_data_patterns, calculate_consistency_score,
                    detect_outliers, flag_anomalies_in_relationships,
                    flag_redundant_columns, impute_missing_values)

DEFAULT_WEIGHTS = {c: 1.0 for c in CHARACTERISTICS}


@dataclass
class Report:
    """The result of :func:`assess`.

    ``scores`` holds the five ISO/IEC 25012 characteristics as ratios in
    ``[0, 1]`` (NaN when not applicable), ``overall`` their weighted mean, and
    ``measures`` the fifteen properties with their ``a`` and ``b`` counts.
    ``plausibility`` is the non-ISO outlier measure, kept out of ``overall``.
    """

    source: str
    n_row: int
    n_col: int
    types: dict[str, str]
    identifiers: list[str]
    parsed_dates: list[str]
    unparsed_dates: pd.DataFrame
    missing: dict
    duplicates: dict | None
    dates: pd.DataFrame
    outliers: dict
    redundancy: dict
    consistency: dict
    correlation: dict
    distribution: pd.DataFrame
    anomalies: dict | None
    measures: pd.DataFrame
    scores: dict[str, float]
    plausibility: float
    overall: float
    spec: Spec
    weights: dict[str, float]
    settings: dict[str, Any]
    timings: dict[str, float]
    elapsed: float
    data: pd.DataFrame | None = field(default=None, repr=False)

    # ------------------------------------------------------------ export

    def to_dict(self) -> dict:
        """The headline numbers as plain Python values, ready for JSON."""
        def num(x):
            return None if x is None or (isinstance(x, float) and math.isnan(x)) else x

        return {
            "source": self.source, "rows": self.n_row, "columns": self.n_col,
            "scores": {k: num(v) for k, v in self.scores.items()},
            "overall": num(self.overall),
            "band": score_band(self.overall),
            "plausibility": num(self.plausibility),
            "measures": [
                {k: (num(v) if isinstance(v, float) else v) for k, v in row.items()}
                for row in self.measures.to_dict("records")
            ],
            "types": self.types,
            "identifiers": self.identifiers,
            "missing": int(self.missing["columns"]["n_missing"].sum()),
            "duplicates": None if self.duplicates is None else self.duplicates["n"],
            "outliers": self.outliers["total"],
            "redundant_pairs": len(self.redundancy["pairs"]),
            "elapsed_seconds": self.elapsed,
        }

    def to_frame(self) -> pd.DataFrame:
        """A one-row frame, for assessing many files and stacking the results."""
        return pd.DataFrame([{
            "source": self.source, "rows": self.n_row, "columns": self.n_col,
            **self.scores, "overall": self.overall, "plausibility": self.plausibility,
            "n_measures_applicable": int(self.measures["applicable"].sum()),
            "n_missing": int(self.missing["columns"]["n_missing"].sum()),
            "n_duplicates": None if self.duplicates is None else self.duplicates["n"],
            "n_outliers": self.outliers["total"],
            "n_redundant_pairs": len(self.redundancy["pairs"]),
            "elapsed_seconds": self.elapsed,
        }])

    def summary(self) -> dict[str, pd.DataFrame]:
        """Tables: scores, measures, columns, redundant pairs, distribution."""
        scores = pd.DataFrame({
            "characteristic": list(self.scores) + ["overall"],
            "score": list(self.scores.values()) + [self.overall],
            "band": [score_band(v) for v in self.scores.values()] + [score_band(self.overall)],
            "weight": [self.weights.get(k) for k in self.scores] + [None],
        })
        scores["percent"] = scores["score"].map(as_pct)
        cols = pd.DataFrame({"column": list(self.types), "type": list(self.types.values())})
        cols = cols.merge(self.missing["columns"], on="column", how="left")
        cols = cols.merge(self.outliers["by_column"][["column", "n_outliers"]], on="column", how="left")
        cols["vif"] = cols["column"].map(self.consistency["vif"].to_dict())
        return {"scores": scores, "measures": self.measures, "columns": cols,
                "redundant_pairs": self.redundancy["pairs"], "distribution": self.distribution}

    # ------------------------------------------------------------ display

    def _measured(self):
        m = self.measures
        total = m.groupby("characteristic").size()
        applied = m[m["applicable"]].groupby("characteristic").size()
        return {c: (int(applied.get(c, 0)), int(total.get(c, 0))) for c in CHARACTERISTICS}

    def __str__(self) -> str:
        out = ["Data quality report", "=" * 19,
               f"Source:  {self.source}",
               f"Size:    {self.n_row:,} rows x {self.n_col:,} columns",
               f"Elapsed: {self.elapsed:.2f}s", "",
               "ISO/IEC 25012 characteristics"]
        measured = self._measured()
        for name, score in self.scores.items():
            of = f"{measured[name][0]}/{measured[name][1]} measures"
            if math.isnan(score):
                out.append(f"  * {name}: not applicable ({of})")
            else:
                out.append(f"  * {name}: {score:.3f} ({as_pct(score)}%) - {score_band(score)} ({of})")
        if not math.isnan(self.overall):
            out += ["", f"Overall: {self.overall:.3f} ({as_pct(self.overall)}%) - {score_band(self.overall)}"]
        if not math.isnan(self.plausibility):
            out += ["", f"Not ISO: plausibility {self.plausibility:.3f} ({as_pct(self.plausibility)}%) - "
                        "outliers against a derived interval, excluded from the overall score."]
        n_na = int((~self.measures["applicable"]).sum())
        if n_na:
            out += ["", f"{n_na} of {len(self.measures)} measures need a declared expectation. "
                        "See report.measures and datagrade.Spec."]
        out += ["", "Findings"]
        cols = self.missing["columns"]
        out.append(f"  * Missing values: {int(cols['n_missing'].sum()):,} across "
                   f"{int((cols['n_missing'] > 0).sum())} column(s)")
        if self.missing["high_missing_columns"]:
            out.append(f"  * Heavily incomplete columns: {', '.join(map(str, self.missing['high_missing_columns']))}")
        if self.duplicates is not None:
            out.append(f"  * Duplicate rows: {self.duplicates['n']:,} ({self.duplicates['rate'] * 100:.2f}%)")
        n_tested = int(self.outliers["by_column"]["n_tested"].sum())
        out.append(f"  * Outliers ({self.settings['outlier_method']}): {self.outliers['total']:,} of "
                   f"{n_tested:,} numeric values")
        if self.identifiers:
            out.append(f"  * Identifier column(s) (excluded from statistics): {', '.join(map(str, self.identifiers))}")
        else:
            out.append("  * No identifier column detected")
        pairs = self.redundancy["pairs"]
        if len(pairs):
            top = pairs.iloc[0]
            out.append(f"  * Redundant pairs above |r| > {self.settings['correlation_threshold']}: {len(pairs)} "
                       f"(strongest {top['column_1']}~{top['column_2']} at {top['correlation']:.2f})")
            out.append(f"  * Suggested to drop: {', '.join(map(str, self.redundancy['columns']))}")
        else:
            out.append("  * No redundant column pairs")
        if self.consistency["inflated"]:
            out.append(f"  * VIF above {self.settings['vif_threshold']}: "
                       f"{', '.join(map(str, self.consistency['inflated']))}")
        for row in self.unparsed_dates.itertuples():
            out.append(f"  * Dates in another format: {row.n} in {row.column} (e.g. {row.examples}), "
                       "counted against format consistency")
        if len(self.dates):
            out.append(f"  * Date columns: {len(self.dates)}, future dates {int(self.dates['n_future'].sum())}, "
                       f"stale {int(self.dates['n_stale'].sum())}")
        non_normal = self.distribution.loc[~self.distribution["normal"], "column"].tolist()
        if non_normal:
            out.append(f"  * Non-normal columns (Shapiro-Wilk p < 0.05): {', '.join(map(str, non_normal))}")
        if self.anomalies is not None:
            out.append(f"  * Relationship anomalies: {self.anomalies['n']} rows "
                       f"({self.anomalies['rate'] * 100:.2f}%)")
        return "\n".join(out)

    def __repr__(self) -> str:
        score = "n/a" if math.isnan(self.overall) else f"{self.overall:.3f} ({score_band(self.overall)})"
        return f"<datagrade.Report {self.source!r}: {self.n_row:,} x {self.n_col:,}, overall {score}>"

    def _repr_html_(self) -> str:
        from html import escape

        def cell(v):
            return "n/a" if v is None or (isinstance(v, float) and math.isnan(v)) else f"{v:.3f}"

        rows = "".join(
            f"<tr><td>{escape(k)}</td><td>{cell(v)}</td><td>{score_band(v)}</td></tr>"
            for k, v in self.scores.items())
        rows += (f"<tr><th>overall</th><th>{cell(self.overall)}</th>"
                 f"<th>{score_band(self.overall)}</th></tr>")
        m = self.measures.copy()
        m["value"] = m["value"].map(cell)
        table = m[["code", "property", "characteristic", "value", "a", "b", "note"]].to_html(
            index=False, na_rep="")
        return (f"<div><strong>Data quality report</strong> &middot; {escape(self.source)} &middot; "
                f"{self.n_row:,} rows &times; {self.n_col:,} columns"
                f"<table><tr><th>characteristic</th><th>score</th><th>band</th></tr>{rows}</table>"
                f"<details><summary>{int(m['applicable'].sum())} of {len(m)} measures applicable"
                f"</summary>{table}"
                "</details></div>")


def _to_pandas(data) -> pd.DataFrame:
    if isinstance(data, pd.DataFrame):
        return data
    if hasattr(data, "to_pandas"):  # polars, pyarrow
        return data.to_pandas()
    raise TypeError(f"`data` must be a data frame, not {type(data).__name__}.")


def _prepare(data: pd.DataFrame) -> pd.DataFrame:
    """A copy with plain column names and Python date objects as datetimes."""
    data = data.copy()
    data.columns = [str(c) for c in data.columns]
    if data.columns.duplicated().any():
        raise ValueError("Column names must be unique.")
    for c in data.columns:
        if is_character(data[c]):
            present = data[c].dropna()
            if len(present) and present.map(lambda v: isinstance(v, (_dt.date, _dt.datetime))).all():
                data[c] = pd.to_datetime(data[c])
    return data.reset_index(drop=True)


def assess(data=None, *, path=None, spec: Spec | None = None,
           outlier_method: str = "z_score", imputation_method: str = "mean",
           correlation_threshold: float = 0.5, vif_threshold: float = 5,
           category_column: str | None = None, weights: dict[str, float] | None = None,
           clean_text: bool = True, strip_punctuation: bool = False,
           parse_dates: bool = True, check_duplicates: bool = True,
           anomaly_detection: bool = False, sample_size: int = 100_000, seed: int = 1,
           keep_data: bool = False, verbose: bool = False) -> Report:
    """Score a data set on the ISO/IEC 25012 data quality model.

    Six of the fifteen quality properties are computed from the table alone;
    the other nine need a :class:`Spec` and are reported as not applicable,
    never as zero, without one. Pass a pandas or polars frame, or a ``path`` to
    a .csv, .tsv, .xlsx or .parquet file. The caller's data is never modified.
    """
    if outlier_method not in ("z_score", "iqr"):
        raise ValueError("`outlier_method` must be 'z_score' or 'iqr'.")
    if imputation_method not in ("mean", "median", "none"):
        raise ValueError("`imputation_method` must be 'mean', 'median' or 'none'.")
    spec = spec if spec is not None else Spec()
    if not isinstance(spec, Spec):
        raise TypeError(f"`spec` must be a datagrade.Spec, not {type(spec).__name__}.")
    weights = dict(DEFAULT_WEIGHTS if weights is None else weights)
    if "timeliness" in weights:  # the dissertation's name for currentness
        weights["currentness"] = weights.pop("timeliness")

    started = time.perf_counter()
    timings: dict[str, float] = {}

    def step(label, fn, *args, **kwargs):
        t0 = time.perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            timings[label] = time.perf_counter() - t0

    if data is not None:
        frame = _to_pandas(data)
        source = "in-memory data frame"
    elif path is not None:
        frame = read_table(path)
        source = os.path.basename(os.fspath(path))
    else:
        raise ValueError("Supply either `data` or `path`.")
    data = _prepare(frame)
    n_row, n_col = data.shape

    def say(msg):
        if verbose:
            print(msg)

    say(f"Assessing {n_row:,} rows x {n_col:,} columns from {source}...")

    # Dates first: stripping punctuation would turn "2024-01-15" into
    # "20240115" and leave nothing to measure currentness against.
    parsed, unparsed = [], {}
    if parse_dates:
        data, parsed, unparsed = step("parse_dates", parse_date_columns, data)
    if clean_text:
        data = step("clean_text", clean_text_columns, data, strip_punctuation=strip_punctuation)

    types = step("types", detect_data_types, data)
    identifiers = [k for k, v in types.items() if v == "ID"]
    # A surrogate key is perfectly correlated with row order and would dominate
    # the correlation and multicollinearity results.
    analysis = data[[c for c in data.columns if c not in identifiers]]

    missing = step("missing", analyze_missing_data_patterns, data)
    # A value in another date format was present; parsing made it NaN.
    for name, info in unparsed.items():
        i = missing["columns"].index[missing["columns"]["column"] == name][0]
        k = len(info["rows"])
        missing["columns"].loc[i, "n_missing"] -= k
        missing["columns"].loc[i, "rate"] = missing["columns"].loc[i, "n_missing"] / max(n_row, 1)

    duplicates = step("duplicates", detect_duplicates, data) if check_duplicates else None
    dates = step("dates", validate_dates, data)
    imputed = step("impute", impute_missing_values, analysis, imputation_method,
                   group_by=category_column)
    # Outliers on observed values: mean imputation shrinks the standard deviation
    # and suppresses the very z-scores this step looks for.
    outliers = step("outliers", detect_outliers, analysis, method=outlier_method,
                    category_column=category_column)
    plausibility = math.nan if outliers["by_column"].empty else clamp(1 - outliers["rate"])
    redundancy = step("redundancy", flag_redundant_columns, imputed, correlation_threshold)
    consistency = step("consistency", calculate_consistency_score, imputed, vif_threshold)
    correlation = step("correlation", analyze_correlation, imputed, category_column)
    distribution = step("distribution", analyze_distribution, analysis, 5000, seed)
    anomalies = (step("anomalies", flag_anomalies_in_relationships, imputed,
                      sample_size=sample_size, seed=seed) if anomaly_detection else None)

    # Before imputation: a mean written into an empty cell would make the data
    # look complete.
    measures = step("measures", measure_table, data, spec, consistency, vif_threshold, unparsed)
    scores = characteristic_scores(measures)
    overall = overall_score(scores, weights)

    unparsed_df = pd.DataFrame(
        [{"column": k, "n": len(v["rows"]), "examples": ", ".join(map(str, v["examples"]))}
         for k, v in unparsed.items()], columns=["column", "n", "examples"])

    report = Report(
        source=source, n_row=n_row, n_col=n_col, types=types, identifiers=identifiers,
        parsed_dates=parsed, unparsed_dates=unparsed_df, missing=missing,
        duplicates=duplicates, dates=dates, outliers=outliers, redundancy=redundancy,
        consistency=consistency, correlation=correlation, distribution=distribution,
        anomalies=anomalies, measures=measures, scores=scores, plausibility=plausibility,
        overall=overall, spec=spec, weights=weights,
        settings={"outlier_method": outlier_method, "imputation_method": imputation_method,
                  "correlation_threshold": correlation_threshold, "vif_threshold": vif_threshold,
                  "category_column": category_column, "sample_size": sample_size, "seed": seed},
        timings=timings, elapsed=time.perf_counter() - started,
        data=imputed if keep_data else None,
    )
    if verbose:
        print(report)
    return report
