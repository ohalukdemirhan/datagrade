"""Missingness, imputation, outliers, correlation, VIF and distributions."""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from scipy import stats as _scipy_stats

from ._utils import as_float, numeric_cols, numeric_matrix, subsample

# ---------------------------------------------------------------- missingness


def analyze_missing_data_patterns(data: pd.DataFrame, high_threshold: float = 0.3) -> dict:
    """Per-column missing counts, heavily incomplete columns and rows."""
    n = len(data)
    if data.shape[1] == 0 or n == 0:
        return {
            "columns": pd.DataFrame({"column": pd.Series(dtype=object),
                                     "n_missing": pd.Series(dtype=int),
                                     "rate": pd.Series(dtype=float)}),
            "high_missing_columns": [], "n_high_missing_rows": 0, "n_complete_rows": 0,
        }
    na = data.isna().to_numpy()
    n_missing = na.sum(axis=0)
    rate = n_missing / n
    row_missing = na.sum(axis=1)
    return {
        "columns": pd.DataFrame({"column": list(data.columns),
                                 "n_missing": n_missing.astype(int),
                                 "rate": rate.astype(float)}),
        "high_missing_columns": [c for c, r in zip(data.columns, rate) if r > high_threshold],
        "n_high_missing_rows": int((row_missing > data.shape[1] * high_threshold).sum()),
        "n_complete_rows": int((row_missing == 0).sum()),
    }


def _impute(x: np.ndarray, method: str) -> np.ndarray:
    na = np.isnan(x)
    if not na.any():
        return x
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        fill = np.nanmean(x) if method == "mean" else np.nanmedian(x)
    # An entirely missing column stays missing; NaN written back would poison
    # every later statistic.
    if not np.isfinite(fill):
        return x
    x = x.copy()
    x[na] = fill
    return x


def _groups(data: pd.DataFrame, column) -> list[np.ndarray]:
    """Row positions per level of `column`; rows where it is missing belong to none."""
    if column is None or column not in data.columns:
        return [np.arange(len(data))]
    codes, _ = pd.factorize(data[column], sort=True)
    return [np.flatnonzero(codes == k) for k in range(codes.max() + 1)] if len(codes) else []


def impute_missing_values(data: pd.DataFrame, method: str = "mean", group_by=None) -> pd.DataFrame:
    """Fill missing numeric values with the mean or median, optionally per group."""
    if method not in ("mean", "median", "none"):
        raise ValueError("`method` must be 'mean', 'median' or 'none'.")
    if method == "none":
        return data
    data = data.copy()
    cols = numeric_cols(data)
    grouped = group_by is not None and group_by in data.columns
    groups = _groups(data, group_by) if grouped else None
    for c in cols:
        x = as_float(data[c])
        if not np.isnan(x).any():
            continue
        if grouped:
            overall = _impute(x, method)
            x = x.copy()
            for idx in groups:
                x[idx] = _impute(x[idx], method)
            still = np.isnan(x)
            x[still] = overall[still]
        else:
            x = _impute(x, method)
        data[c] = x
    return data


# ---------------------------------------------------------------- outliers


def outlier_flags(x: np.ndarray, method: str = "z_score", threshold: float = 3) -> np.ndarray:
    """Outlier flags for one numeric vector; constant or short vectors flag nothing."""
    ok = np.isfinite(x)
    flags = np.zeros(len(x), dtype=bool)
    if ok.sum() < 3:
        return flags
    v = x[ok]
    if method == "z_score":
        s = np.std(v, ddof=1)
        if not np.isfinite(s) or s == 0:
            return flags
        flags[ok] = np.abs((v - v.mean()) / s) > threshold
    elif method == "iqr":
        q1, q3 = np.quantile(v, [0.25, 0.75])
        iqr = q3 - q1
        if not np.isfinite(iqr) or iqr == 0:
            return flags
        flags[ok] = (v < q1 - 1.5 * iqr) | (v > q3 + 1.5 * iqr)
    else:
        raise ValueError("`method` must be 'z_score' or 'iqr'.")
    return flags


def detect_outliers(data: pd.DataFrame, numeric_columns=None, method: str = "z_score",
                    category_column=None, threshold: float = 3) -> dict:
    """Outliers in every numeric column, within groups when a category is given."""
    cols = list(numeric_columns) if numeric_columns is not None else numeric_cols(data)
    cols = [c for c in cols if c != category_column]
    empty = pd.DataFrame({"column": pd.Series(dtype=object), "n_outliers": pd.Series(dtype=int),
                          "n_tested": pd.Series(dtype=int), "rate": pd.Series(dtype=float)})
    if not cols:
        return {"total": 0, "rate": 0.0, "by_column": empty}
    groups = _groups(data, category_column)
    rows = []
    for c in cols:
        x = as_float(data[c])
        n_out = sum(int(outlier_flags(x[idx], method, threshold).sum()) for idx in groups)
        tested = int(np.isfinite(x).sum())
        rows.append({"column": c, "n_outliers": n_out, "n_tested": tested,
                     "rate": n_out / tested if tested else 0.0})
    by_column = pd.DataFrame(rows)
    total_tested = by_column["n_tested"].sum()
    total = int(by_column["n_outliers"].sum())
    return {"total": total, "rate": total / total_tested if total_tested else 0.0,
            "by_column": by_column}


# ---------------------------------------------------------------- consistency


def _cor(m: pd.DataFrame) -> pd.DataFrame:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return m.corr(method="pearson", min_periods=2)


def vif(data) -> pd.Series:
    """Variance inflation factors from the inverted correlation matrix.

    Algebraically identical to ``1 / (1 - R_j^2)`` but independent of the row
    count. Perfectly collinear columns are reported as ``inf``.
    """
    if not isinstance(data, pd.DataFrame):
        data = pd.DataFrame(np.asarray(data, dtype=float))
    m = numeric_matrix(data)
    if m.shape[1] < 2:
        return pd.Series(dtype=float)
    r = _cor(m).to_numpy(copy=True)
    r[~np.isfinite(r)] = 0
    np.fill_diagonal(r, 1)
    names = list(m.columns)
    aliased: list[str] = []
    eps = np.finfo(float).eps
    while True:
        keep = [c for c in names if c not in aliased]
        if len(keep) < 2:
            break
        ix = [names.index(c) for c in keep]
        sub = r[np.ix_(ix, ix)]
        inv = None
        try:
            with np.errstate(all="ignore"):
                cond = np.linalg.cond(sub, 1)
            # R's solve() refuses a matrix whose reciprocal condition number is
            # below machine epsilon; matching that keeps the two implementations
            # agreeing on which columns are aliased.
            if np.isfinite(cond) and 1 / cond >= eps:
                inv = np.linalg.inv(sub)
        except np.linalg.LinAlgError:
            inv = None
        if inv is not None:
            out = dict(zip(keep, np.diag(inv)))
            out.update({c: np.inf for c in aliased})
            return pd.Series([out[c] for c in names], index=names, dtype=float)
        off = np.abs(sub)
        np.fill_diagonal(off, 0)
        aliased.append(keep[int(np.argmax(off.max(axis=0)))])
    return pd.Series(np.inf, index=names, dtype=float)


def calculate_consistency_score(data: pd.DataFrame, vif_threshold: float = 5) -> dict:
    """Share of numeric columns whose VIF is at or below the threshold."""
    v = vif(data)
    if v.empty:
        return {"score": float("nan"), "vif": v, "inflated": [],
                "note": "fewer than two usable numeric columns"}
    return {"score": float((v <= vif_threshold).sum() / len(v)), "vif": v,
            "inflated": list(v.index[v > vif_threshold]), "note": None}


def flag_redundant_columns(data: pd.DataFrame, correlation_threshold: float = 0.5) -> dict:
    """Column pairs whose absolute correlation exceeds the threshold."""
    m = numeric_matrix(data)
    empty = pd.DataFrame({"column_1": pd.Series(dtype=object), "column_2": pd.Series(dtype=object),
                          "correlation": pd.Series(dtype=float)})
    if m.shape[1] < 2:
        return {"matrix": None, "pairs": empty, "columns": []}
    cm = _cor(m)
    vals = cm.to_numpy()
    names = list(cm.columns)
    pairs = []
    # Column-major over the upper triangle, the order R's which() returns.
    for j in range(len(names)):
        for i in range(j):
            if abs(vals[i, j]) > correlation_threshold:
                pairs.append((names[i], names[j], float(vals[i, j])))
    if not pairs:
        return {"matrix": cm, "pairs": empty, "columns": []}
    pairs_df = pd.DataFrame(pairs, columns=["column_1", "column_2", "correlation"])
    pairs_df = pairs_df.iloc[np.argsort(-pairs_df["correlation"].abs().to_numpy(), kind="stable")]
    pairs_df = pairs_df.reset_index(drop=True)
    drop: list[str] = []
    live = pairs_df
    while len(live):
        counts = pd.concat([live["column_1"], live["column_2"]]).value_counts()
        ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0].lower(), kv[0]))
        worst = ranked[0][0]
        drop.append(worst)
        live = live[(live["column_1"] != worst) & (live["column_2"] != worst)]
    return {"matrix": cm, "pairs": pairs_df, "columns": drop}


def analyze_correlation(data: pd.DataFrame, category_column=None) -> dict:
    """The correlation matrix overall and, optionally, per category."""
    def pairwise(frame):
        m = numeric_matrix(frame)
        return _cor(m) if m.shape[1] >= 2 else None

    by_group = None
    if category_column is not None and category_column in data.columns:
        by_group = {}
        for level, sub in data.groupby(category_column, sort=True, observed=True, dropna=True):
            by_group[level] = pairwise(sub)
    return {"overall": pairwise(data), "by_group": by_group}


# ---------------------------------------------------------------- distribution


def sample_skewness(x: np.ndarray) -> float:
    x = x[np.isfinite(x)]
    if x.size < 3:
        return float("nan")
    s = np.std(x, ddof=1)
    if not np.isfinite(s) or s == 0:
        return float("nan")
    return float(np.mean(((x - x.mean()) / s) ** 3))


def sample_kurtosis(x: np.ndarray) -> float:
    """Excess kurtosis: a normal distribution scores 0."""
    x = x[np.isfinite(x)]
    if x.size < 4:
        return float("nan")
    s = np.std(x, ddof=1)
    if not np.isfinite(s) or s == 0:
        return float("nan")
    return float(np.mean(((x - x.mean()) / s) ** 4) - 3)


def analyze_distribution(data: pd.DataFrame, sample_size: int = 5000, seed: int = 1) -> pd.DataFrame:
    """Skewness, excess kurtosis and a Shapiro-Wilk test for every numeric column.

    The test is defined for at most 5,000 observations, so larger columns are
    tested on a deterministic subsample and the sample size used is reported.
    """
    cols = numeric_cols(data)
    columns = ["column", "n", "skewness", "excess_kurtosis", "shapiro_p", "shapiro_n", "normal"]
    rows = []
    for c in cols:
        v = as_float(data[c])
        v = v[np.isfinite(v)]
        probe = subsample(v, min(sample_size, 5000), seed=seed)
        p = float("nan")
        if len(np.unique(probe)) > 2 and len(probe) >= 3:
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    p = float(_scipy_stats.shapiro(probe).pvalue)
            except Exception:  # noqa: BLE001 - any failure means "not tested"
                p = float("nan")
        rows.append({"column": c, "n": int(v.size), "skewness": sample_skewness(v),
                     "excess_kurtosis": sample_kurtosis(v), "shapiro_p": p,
                     "shapiro_n": int(len(probe)), "normal": bool(np.isfinite(p) and p >= 0.05)})
    return pd.DataFrame(rows, columns=columns)


# ---------------------------------------------------------------- anomalies


def flag_anomalies_in_relationships(data: pd.DataFrame, target=None, sample_size: int = 20000,
                                    sd_threshold: float = 2, ntree: int = 100, seed: int = 1):
    """Rows whose residual from a random forest exceeds `sd_threshold` SDs.

    Needs scikit-learn (``pip install pydatagrade[anomaly]``). Returns None when
    it is missing or the data has too few numeric columns.
    """
    try:
        from sklearn.ensemble import RandomForestRegressor
    except ImportError:
        warnings.warn("scikit-learn is not installed; skipping anomaly detection.", stacklevel=2)
        return None
    m = numeric_matrix(data)
    if m.shape[1] < 2:
        return None
    complete = m.notna().all(axis=1).to_numpy()
    m = m[complete]
    if len(m) < 20:
        return None
    target = target if target is not None else m.columns[0]
    if target not in m.columns:
        return None
    features = [c for c in m.columns if c != target]
    train = subsample(m, sample_size, seed=seed)
    # randomForest's regression defaults: p/3 features per split, leaves of 5.
    model = RandomForestRegressor(n_estimators=ntree, max_features=max(len(features) // 3, 1),
                                  min_samples_leaf=5, random_state=seed)
    model.fit(train[features].to_numpy(), train[target].to_numpy())
    residuals = np.abs(model.predict(m[features].to_numpy()) - m[target].to_numpy())
    s = np.std(residuals, ddof=1)
    if not np.isfinite(s) or s == 0:
        return None
    flagged = residuals > residuals.mean() + sd_threshold * s
    rows = np.flatnonzero(complete)[flagged]
    return {"target": target, "n": int(rows.size), "rate": rows.size / len(data),
            "examples": data.iloc[rows].head(5), "trained_on": len(train)}
