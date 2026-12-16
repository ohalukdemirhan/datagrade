"""compare(): what changed between two deliveries of the same data set."""

from __future__ import annotations

import math
import warnings
from dataclasses import dataclass

import numpy as np
import pandas as pd

from ._utils import as_pct
from .assess import Report, assess
from .spec import Spec


def _add_change(df: pd.DataFrame, tolerance: float, higher_is_better: bool = True) -> pd.DataFrame:
    df = df.copy()
    df["change"] = df["new"] - df["old"]
    rise = (df["change"] > tolerance).to_numpy()
    fall = (df["change"] < -tolerance).to_numpy()
    better, worse = (rise, fall) if higher_is_better else (fall, rise)
    status = np.array(["unchanged"] * len(df), dtype=object)
    status[worse] = "declined"
    status[better] = "improved"
    old_na, new_na = df["old"].isna().to_numpy(), df["new"].isna().to_numpy()
    status[new_na] = "lost"
    status[old_na] = "gained"
    status[old_na & new_na] = "not applicable"
    df["status"] = status
    return df


@dataclass
class Comparison:
    """The result of :func:`compare`. Every table has old, new, change, status."""

    overall: pd.DataFrame
    scores: pd.DataFrame
    measures: pd.DataFrame
    schema: dict
    rows: dict
    duplicates: pd.DataFrame | None
    missing: pd.DataFrame
    tolerance: float
    old: Report
    new: Report

    def to_frame(self) -> pd.DataFrame:
        return self.measures

    def __repr__(self) -> str:
        o = self.overall.iloc[0]
        return f"<datagrade.Comparison overall {o['old']:.3f} -> {o['new']:.3f} ({o['status']})>"

    def __str__(self) -> str:
        def fmt(v):
            return "n/a" if v is None or (isinstance(v, float) and math.isnan(v)) else f"{v:.3f}"

        def arrow(r):
            return f"{fmt(r['old'])} -> {fmt(r['new'])} ({r['status']})"

        out = ["Data quality comparison", "=" * 23,
               f"Rows: {self.rows['old']:,} -> {self.rows['new']:,}", "",
               "ISO/IEC 25012 characteristics"]
        out += [f"  * {r['characteristic']}: {arrow(r)}" for _, r in self.scores.iterrows()]
        out += ["", f"Overall: {arrow(self.overall.iloc[0])}", "", "Measures that changed"]
        order = ["declined", "lost", "gained", "improved"]
        moved = self.measures[self.measures["status"].isin(order)].copy()
        if len(moved):
            moved["_o"] = moved["status"].map(order.index)
            for _, r in moved.sort_values("_o", kind="stable").iterrows():
                out.append(f"  * {r['code']} {r['property']}: {arrow(r)}")
        else:
            out.append(f"  None beyond the tolerance of {self.tolerance}.")
        out += ["", "What changed in the data"]
        quiet = True
        if self.schema["added"]:
            out.append(f"  * Columns added: {', '.join(self.schema['added'])}")
            quiet = False
        if self.schema["removed"]:
            out.append(f"  * Columns removed: {', '.join(self.schema['removed'])}")
            quiet = False
        rt = self.schema["retyped"]
        if len(rt):
            out.append("  * Type changed: " + ", ".join(
                f"{r.column} ({r.old} -> {r.new})" for r in rt.itertuples()))
            quiet = False
        worse = self.missing[self.missing["status"] == "declined"]
        if len(worse):
            out.append("  * More missing values in: " + ", ".join(
                f"{r.column} ({as_pct(r.old)}% -> {as_pct(r.new)}%)" for r in worse.itertuples()))
            quiet = False
        if self.duplicates is not None and self.duplicates.iloc[0]["status"] != "unchanged":
            d = self.duplicates.iloc[0]
            out.append(f"  * Duplicate rate: {d['old'] * 100:.2f}% -> {d['new'] * 100:.2f}% ({d['status']})")
            quiet = False
        if quiet:
            out.append("  No structural change detected.")
        return "\n".join(out)


def _incomparable(old: Report, new: Report) -> None:
    differs = []
    if old.spec != new.spec:
        differs.append("specification")
    strip = lambda s: {k: v for k, v in s.items() if k != "sample_size"}  # noqa: E731
    if strip(old.settings) != strip(new.settings):
        differs.append("settings")
    if differs:
        warnings.warn(
            f"The two reports were produced with different {' and '.join(differs)}. "
            "Score changes may reflect the yardstick rather than the data. "
            "Pass data frames to compare under one Spec.", stacklevel=3)


def compare(old, new, spec: Spec | None = None, tolerance: float = 0.01, **kwargs) -> Comparison:
    """Compare two versions of a data set measure by measure.

    Both are scored under the same :class:`Spec` and settings, so a change in a
    score is a change in the data and not in the yardstick. A measure that is
    computable in one version only is reported as ``lost`` or ``gained``, not
    as a numeric change. Pass two frames, or two :class:`Report` objects.
    """
    if isinstance(tolerance, bool) or not isinstance(tolerance, (int, float)) or not tolerance >= 0:
        raise ValueError("`tolerance` must be a single non-negative number.")
    if isinstance(old, Report) and isinstance(new, Report):
        if spec is not None or kwargs:
            warnings.warn("`spec` and keyword arguments are ignored when two reports are compared.",
                          stacklevel=2)
        _incomparable(old, new)
        r_old, r_new = old, new
    elif isinstance(old, Report) or isinstance(new, Report):
        raise TypeError("`old` and `new` must both be data frames or both be Reports.")
    else:
        r_old = assess(old, spec=spec, **kwargs)
        r_new = assess(new, spec=spec, **kwargs)

    mo, mn = r_old.measures, r_new.measures.set_index("code")
    measures = pd.DataFrame({"code": mo["code"], "property": mo["property"],
                             "characteristic": mo["characteristic"], "old": mo["value"],
                             "new": mo["code"].map(mn["value"])})
    measures = _add_change(measures, tolerance)
    scores = _add_change(pd.DataFrame({"characteristic": list(r_old.scores),
                                       "old": list(r_old.scores.values()),
                                       "new": [r_new.scores.get(k, math.nan) for k in r_old.scores]}),
                         tolerance)
    overall = _add_change(pd.DataFrame({"old": [r_old.overall], "new": [r_new.overall]}), tolerance)

    old_cols, new_cols = list(r_old.types), list(r_new.types)
    shared = [c for c in old_cols if c in r_new.types]
    retyped = [c for c in shared if r_old.types[c] != r_new.types[c]]
    schema = {
        "added": [c for c in new_cols if c not in r_old.types],
        "removed": [c for c in old_cols if c not in r_new.types],
        "retyped": pd.DataFrame({"column": retyped,
                                 "old": [r_old.types[c] for c in retyped],
                                 "new": [r_new.types[c] for c in retyped]}),
    }
    rate_old = r_old.missing["columns"].set_index("column")["rate"]
    rate_new = r_new.missing["columns"].set_index("column")["rate"]
    missing = _add_change(pd.DataFrame({"column": shared,
                                        "old": [rate_old.get(c, math.nan) for c in shared],
                                        "new": [rate_new.get(c, math.nan) for c in shared]}),
                          tolerance, higher_is_better=False)
    missing["_abs"] = -missing["change"].abs()
    missing = missing.sort_values(["_abs", "column"], kind="stable").drop(columns="_abs")
    missing = missing.reset_index(drop=True)
    duplicates = None
    if r_old.duplicates is not None and r_new.duplicates is not None:
        duplicates = _add_change(pd.DataFrame({"old": [r_old.duplicates["rate"]],
                                               "new": [r_new.duplicates["rate"]]}),
                                 tolerance, higher_is_better=False)
    return Comparison(overall=overall, scores=scores, measures=measures, schema=schema,
                      rows={"old": r_old.n_row, "new": r_new.n_row}, duplicates=duplicates,
                      missing=missing, tolerance=tolerance, old=r_old, new=r_new)
