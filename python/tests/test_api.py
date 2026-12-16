import datetime as dt
import json
import math

import numpy as np
import pandas as pd
import pytest

import datagrade as dg
from datagrade.cli import main


@pytest.fixture
def orders():
    rng = np.random.default_rng(0)
    n = 200
    df = pd.DataFrame({
        "order_id": [f"A{i:04d}" for i in range(n)],
        "country": rng.choice(["GB", "TR", "DE"], n),
        "placed": pd.date_range("2026-01-01", periods=n, freq="D"),
        "qty": rng.integers(1, 10, n).astype(float),
        "price": rng.lognormal(3, 0.5, n),
    })
    df.loc[[3, 9, 27], "qty"] = np.nan
    return df


def test_zero_config_scores_and_not_applicable(orders):
    r = dg.assess(orders)
    assert set(r.scores) == set(dg.CHARACTERISTICS)
    assert math.isnan(r.scores["accuracy"]) and math.isnan(r.scores["credibility"])
    m = r.measures.set_index("code")
    assert m.loc["COMP_VAL_ESP", "a"] == 200 * 5 - 3
    assert m.loc["COMP_REG", "a"] == 197
    assert not m.loc["RAN_EXAC", "applicable"]
    assert r.identifiers == ["order_id"]
    assert 0 <= r.overall <= 1


def test_input_is_not_modified(orders):
    before = orders.copy()
    dg.assess(orders, keep_data=True)
    pd.testing.assert_frame_equal(orders, before)


def test_spec_switches_on_measures(orders):
    spec = dg.Spec(ranges={"price": (5, 40)}, domains={"country": ["GB", "TR"]},
                   rules={"positive": "qty > 0", "cheap": lambda d: d["price"] < 1000},
                   expected_records=250, as_of=dt.date(2026, 12, 1), max_age=dt.timedelta(days=400))
    r = dg.assess(orders, spec=spec)
    m = r.measures.set_index("code")
    assert m.loc["COMP_FICH", "value"] == pytest.approx(200 / 250)
    assert m.loc["EXAC_SINT", "b"] == 200
    # Missing quantities make the rule unknown, not false.
    assert m.loc["CONS_SEMAN", "b"] == 197 + 200
    assert m.loc["CONS_SEMAN", "a"] == 197 + 200
    assert m.loc["CONV_ACT", "a"] == 200
    assert not math.isnan(r.scores["accuracy"])


def test_bad_rule_is_reported_not_scored(orders):
    r = dg.assess(orders, spec=dg.Spec(rules={"typo": "nope > 1"}))
    row = r.measures.set_index("code").loc["CONS_SEMAN"]
    assert not row["applicable"] and "typo" in row["note"]


@pytest.mark.parametrize("bad", [
    {"ranges": {"x": (3, 1)}}, {"patterns": {"x": "("}}, {"expected_records": 0},
    {"rules": {"r": 3}}, {"max_age": -1}, {"domains": ["x"]},
])
def test_spec_validation(bad):
    with pytest.raises(ValueError):
        dg.Spec(**bad)


def test_nullable_dtypes_and_polars(orders):
    nullable = orders.convert_dtypes()
    a, b = dg.assess(orders), dg.assess(nullable)
    assert a.measures["a"].equals(b.measures["a"]) or np.allclose(
        a.measures["a"].fillna(-1), b.measures["a"].fillna(-1))
    pl = pytest.importorskip("polars")
    c = dg.assess(pl.from_pandas(orders))
    assert c.overall == pytest.approx(a.overall)


def test_python_dates_in_object_columns():
    df = pd.DataFrame({"when": [dt.date(2026, 1, 1), dt.date(2026, 2, 1), None], "x": [1, 2, 3]})
    r = dg.assess(df, spec=dg.Spec(as_of=dt.date(2026, 6, 1)))
    assert r.types["when"] == "Date"
    assert r.measures.set_index("code").loc["CONV_ACT", "b"] == 2


def test_day_first_strings_are_not_year_15():
    days = pd.date_range("2026-11-01", periods=20)
    df = pd.DataFrame({"when": days.strftime("%d/%m/%Y"), "x": range(20)})
    r = dg.assess(df)
    assert r.parsed_dates == ["when"]
    assert str(r.dates.loc[0, "min"]) == "2026-11-01"


def test_report_exports(orders):
    r = dg.assess(orders)
    json.dumps(r.to_dict())
    assert r.to_frame().shape[0] == 1
    s = r.summary()
    assert {"scores", "measures", "columns"} <= set(s)
    assert "Data quality report" in str(r)
    assert "<table>" in r._repr_html_()
    assert repr(r).startswith("<datagrade.Report")


def test_empty_and_degenerate_frames():
    for df in [pd.DataFrame(), pd.DataFrame({"a": []}), pd.DataFrame({"a": [np.nan] * 5}),
               pd.DataFrame({"a": [1.0] * 5, "b": ["x"] * 5})]:
        r = dg.assess(df)
        str(r)


def test_compare(orders):
    new = orders.copy()
    new.loc[:60, "qty"] = np.nan
    new = new.drop(columns="price")
    cmp = dg.compare(orders, new)
    assert cmp.schema["removed"] == ["price"]
    assert cmp.missing.iloc[0]["column"] == "qty"
    assert cmp.missing.iloc[0]["status"] == "declined"
    assert cmp.overall.iloc[0]["status"] in {"declined", "unchanged"}
    assert "Columns removed: price" in str(cmp)
    with pytest.warns(UserWarning):
        dg.compare(dg.assess(orders), dg.assess(orders, outlier_method="iqr"))
    with pytest.raises(TypeError):
        dg.compare(dg.assess(orders), orders)


def test_anomalies(orders):
    pytest.importorskip("sklearn")
    r = dg.assess(orders, anomaly_detection=True)
    assert r.anomalies is not None and r.anomalies["n"] >= 0


def test_cli(tmp_path, capsys, orders):
    path = tmp_path / "orders.csv"
    orders.to_csv(path, index=False)
    assert main([str(path)]) == 0
    assert "Data quality report" in capsys.readouterr().out
    assert main([str(path), "--json", "--min-score", "0.999"]) == 1
    assert json.loads(capsys.readouterr().out)["rows"] == 200
    spec = tmp_path / "spec.json"
    spec.write_text(json.dumps({"ranges": {"price": [5, 40]}, "rules": {"pos": "qty > 0"}}))
    assert main([str(path), "--spec", str(spec), "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["scores"]["accuracy"] is not None
    worse = tmp_path / "worse.csv"
    orders.assign(qty=np.nan).to_csv(worse, index=False)
    assert main(["compare", str(path), str(worse), "--fail-on-decline"]) == 1
