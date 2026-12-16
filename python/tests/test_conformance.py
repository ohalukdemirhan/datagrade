"""The Python port must reproduce the R package on the same files.

tests/conformance/expected.json is written by generate.R from the R package.
Counts must agree exactly; derived statistics to 1e-9; Shapiro-Wilk p-values
to 1e-6, since R and SciPy run different builds of the same algorithm.
"""

import json
import math
from pathlib import Path

import pytest

import datagrade as dg

HERE = Path(__file__).parent / "conformance"
EXPECTED = json.loads((HERE / "expected.json").read_text())
CASES = EXPECTED["cases"]


def vec(x):
    """jsonlite writes a length-one R vector as a scalar."""
    if x is None:
        return []
    return x if isinstance(x, list) else [x]


def spec_for(case):
    s = dict(EXPECTED["specs"].get(case) or {})
    s.setdefault("as_of", "2026-06-30")
    return dg.Spec.from_dict(s)


def close(a, b, tol=1e-9):
    if a is None or b is None:
        return (a is None or (isinstance(a, float) and math.isnan(a))) and \
               (b is None or (isinstance(b, float) and math.isnan(b)))
    if isinstance(a, float) and math.isinf(a):
        return b >= 1e300 if a > 0 else b <= -1e300
    return math.isclose(a, b, rel_tol=tol, abs_tol=tol)


@pytest.fixture(scope="module")
def reports():
    cache = {}

    def get(key):
        if key not in cache:
            want = CASES[key]
            settings = EXPECTED["settings"][want["settings"]] or {}
            cache[key] = dg.assess(path=HERE / "data" / f"{want['case']}.csv",
                                   spec=spec_for(want["case"]), **settings)
        return cache[key]
    return get


@pytest.mark.parametrize("key", sorted(CASES))
def test_structure(reports, key):
    r, want = reports(key), CASES[key]
    assert (r.n_row, r.n_col) == (want["n_row"], want["n_col"])
    assert r.types == want["types"]
    assert r.parsed_dates == vec(want["parsed_dates"])
    assert dict(zip(r.unparsed_dates["column"], r.unparsed_dates["n"])) == (want["unparsed"] or {})
    assert dict(zip(r.missing["columns"]["column"], r.missing["columns"]["n_missing"])) == want["missing"]
    assert r.missing["n_complete_rows"] == want["n_complete_rows"]
    assert r.duplicates["n"] == want["duplicates"]
    got_dates = [{"column": d.column, "min": str(d.min), "max": str(d.max), "n_future": d.n_future}
                 for d in r.dates.itertuples()]
    assert got_dates == want["dates"]


@pytest.mark.parametrize("key", sorted(CASES))
def test_measures(reports, key):
    r, want = reports(key), CASES[key]
    got = r.measures.set_index("code")
    assert list(got.index) == [m["code"] for m in want["measures"]]
    for m in want["measures"]:
        row = got.loc[m["code"]]
        assert bool(row["applicable"]) == m["applicable"], m["code"]
        assert close(row["a"], m["a"]), (m["code"], row["a"], m["a"])
        assert close(row["b"], m["b"]), (m["code"], row["b"], m["b"])
        assert close(row["value"], m["value"]), m["code"]
    for k, v in want["scores"].items():
        assert close(r.scores[k], v), k
    assert close(r.overall, want["overall"])
    assert close(r.plausibility, want["plausibility"])


@pytest.mark.parametrize("key", sorted(CASES))
def test_statistics(reports, key):
    r, want = reports(key), CASES[key]
    assert dict(zip(r.outliers["by_column"]["column"], r.outliers["by_column"]["n_outliers"])) == \
        (want["outliers"] or {})
    assert len(r.redundancy["pairs"]) == want["redundant_pairs"]
    assert r.redundancy["columns"] == vec(want["redundant_drop"])
    vif = r.consistency["vif"]
    assert list(vif.index) == list((want["vif"] or {}).keys())
    for k, v in (want["vif"] or {}).items():
        assert close(vif[k], v, 1e-7), k
    assert r.consistency["inflated"] == vec(want["inflated"])
    dist = r.distribution.set_index("column")
    assert list(dist.index) == [d["column"] for d in want["distribution"]]
    for d in want["distribution"]:
        row = dist.loc[d["column"]]
        assert close(row["skewness"], d["skewness"]), d["column"]
        assert close(row["excess_kurtosis"], d["excess_kurtosis"]), d["column"]
        assert close(row["shapiro_p"], d["shapiro_p"], 1e-6), d["column"]
