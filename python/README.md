# datagrade for Python

[![PyPI](https://img.shields.io/pypi/v/pydatagrade?style=flat-square&color=2a78d6)](https://pypi.org/project/pydatagrade/)
[![Python](https://img.shields.io/pypi/pyversions/pydatagrade?style=flat-square)](https://pypi.org/project/pydatagrade/)
[![model](https://img.shields.io/badge/model-ISO%2FIEC%2025012-1baf7a?style=flat-square)](#the-fifteen-properties)
[![licence](https://img.shields.io/badge/licence-MIT-52514e?style=flat-square)](LICENSE)
[![tests](https://github.com/ohalukdemirhan/datagrade/actions/workflows/python.yaml/badge.svg)](https://github.com/ohalukdemirhan/datagrade/actions/workflows/python.yaml)

**Data quality scores for pandas and polars, with no configuration.**

Pass a data frame and you get a score. `datagrade` assesses a tabular data set
against the **ISO/IEC 25012 data quality model**: five characteristics
(accuracy, completeness, consistency, credibility and currentness) measured
through fifteen quality properties. Each property is a ratio of counted data
items, `A / B`, which is the form ISO/IEC 25024 measures take.

Six of the fifteen properties can be computed from the table alone, so it runs
on any CSV, Excel sheet, Parquet file or data frame with no schema, no
expectations suite and no data dictionary written first. The other nine
compare the data against something you declare. Declare it and those measures
are computed. Declare nothing and they are reported as *not applicable*, never
as zero.

This is the Python port of the
[datagrade R package](https://ohalukdemirhan.github.io/datagrade/). Both
packages produce the same numbers on the same file; see [Same numbers as
R](#same-numbers-as-r).

## Install

```bash
pip install pydatagrade
```

The PyPI name is `pydatagrade` because `datagrade` was already taken. You still
import it as `datagrade`. Optional extras: `pydatagrade[polars]`, `[excel]`,
`[parquet]`, `[anomaly]` (scikit-learn).

## Use

```python
import pandas as pd
import datagrade as dg

df = pd.read_csv("https://raw.githubusercontent.com/mwaskom/seaborn-data/master/penguins.csv")
report = dg.assess(df)
print(report)
```

```
Data quality report
===================
Source:  in-memory data frame
Size:    344 rows x 7 columns

ISO/IEC 25012 characteristics
  * accuracy: not applicable (0/3 measures)
  * completeness: 0.987 (98.7%) - good (3/4 measures)
  * consistency: 0.875 (87.5%) - warning (2/4 measures)
  * credibility: not applicable (0/2 measures)
  * currentness: not applicable (0/2 measures)

Overall: 0.931 (93.1%) - good

Findings
  * Missing values: 19 across 5 column(s)
  * Duplicate rows: 0 (0.00%)
  * Outliers (z_score): 0 of 1,368 numeric values
  * Redundant pairs above |r| > 0.5: 4 (strongest flipper_length_mm~body_mass_g at 0.87)
  * VIF above 5: flipper_length_mm
  * Non-normal columns (Shapiro-Wilk p < 0.05): bill_length_mm, bill_depth_mm, ...
```

The report is an object, not just console text:

```python
report.overall                # 0.931
report.scores                 # {'accuracy': nan, 'completeness': 0.987, ...}
report.measures               # the fifteen properties, with A and B counts
report.summary()["columns"]   # type, missing, outliers and VIF per column
report.to_dict()              # JSON-ready
report.to_frame()             # one row: stack many files into one table
```

In Jupyter the report renders as a table.

### Declare what the data should look like

```python
spec = dg.Spec(
    domains={"species": ["Adelie", "Chinstrap", "Gentoo"], "sex": ["MALE", "FEMALE"]},
    ranges={"body_mass_g": (2500, 6500), "flipper_length_mm": (170, 235)},
    rules={"bill_shape": "bill_length_mm > bill_depth_mm"},
)
dg.assess(df, spec=spec).scores
# {'accuracy': 1.0, 'completeness': 0.987, 'consistency': 0.917, ...}
```

Every field of `Spec` is optional. `required`, `expected_records`,
`null_equivalents`, `patterns`, `domains`, `ranges`, `reference` with
`reference_key`, `foreign_keys`, `rules`, `formats`, `credible_ranges`,
`credible_domains`, `source_trust` with `trusted_sources`, `update_column`,
`update_interval`, `max_age` and `as_of` each turn on the measures that depend
on them. A rule is a `DataFrame.eval` expression or a function that takes the
frame and returns a boolean Series. When a rule refers to a missing value, the
result for that record is unknown rather than false.

### Compare two deliveries of the same data set

```python
cmp = dg.compare(last_month, this_month)
print(cmp)            # scores, measures that moved, columns added/removed/retyped
cmp.missing           # missing rate per shared column, worst change first
```

Both versions are scored under the same spec and settings, so any change in a
score comes from the data, not from the yardstick.

### Command line and CI

```bash
datagrade orders.csv
datagrade orders.csv --spec spec.json --json
datagrade orders.csv --min-score 0.9          # exit 1 below 0.9: a CI gate
datagrade compare old.csv new.csv --fail-on-decline
```

`spec.json` holds the same fields as `Spec`, with rules written as expression
strings.

## How it differs

| | needs a schema or expectations first | gives a score | follows a standard |
|---|---|---|---|
| Great Expectations, pandera | yes | pass/fail per check | no |
| ydata-profiling | no | no, it gives a profile | no |
| **datagrade** | no; optional `Spec` adds measures | yes, per characteristic and overall | ISO/IEC 25012 / 25024 |

These tools work well together. Use datagrade for a quick first reading of an
unfamiliar file or as a quality gate on every delivery, and a validation
framework for contracts you have already written down.

## The fifteen properties

| Characteristic | Property | Code | Without a spec |
|---|---|---|---|
| Accuracy | Syntactic accuracy | `EXAC_SINT` | needs patterns or domains |
| | Semantic accuracy | `EXAC_SEMAN` | needs a reference |
| | Accuracy range | `RAN_EXAC` | needs ranges |
| Completeness | Record completeness | `COMP_REG` | **computed** |
| | Data value completeness | `COMP_VAL_ESP` | **computed** |
| | File completeness | `COMP_FICH` | needs expected records |
| | False completeness | `FAL_COMP_FICH` | **computed** (null-equivalents such as "N/A") |
| Consistency | Referential integrity | `INT_REF` | needs foreign keys |
| | Risk of inconsistency | `RIES_INCO` | **computed** (multicollinearity) |
| | Semantic consistency | `CONS_SEMAN` | needs rules |
| | Format consistency | `CONS_FORM` | **computed** (dominant format per column) |
| Credibility | Data values credibility | `CRED_VAL_DAT` | needs credible ranges or domains |
| | Source credibility | `CRED_FUEN` | needs source trust |
| Currentness | Update frequency | `FREC_ACT` | needs an update interval |
| | Timeliness of update | `CONV_ACT` | **computed** when there is a date column |

A characteristic's score is the unweighted mean of its applicable properties,
and the overall score is the weighted mean of the applicable characteristics
(`weights=`). ISO/IEC 25024 does not define how properties combine, so this
aggregation is the package's own choice. A separate, non-ISO `plausibility`
score (outliers against an interval derived from the data) is reported but
kept out of the overall score.

Alongside the scores the report covers missing-data patterns, duplicates,
identifier columns, outliers (z-score or IQR, optionally per category),
redundant column pairs, VIFs, skewness, kurtosis and Shapiro-Wilk tests,
impossible and stale dates, and, optionally, rows whose relationships look
anomalous to a random forest.

## Same numbers as R

`tests/conformance/` holds eleven data sets, from `iris` to a deliberately
messy orders extract with blanks, null-equivalents, two date formats and
duplicate keys. The R package scores each one with two sets of options and
writes the results to `expected.json`. The Python tests read the same CSV
files and must reproduce every count exactly, the statistics to 1e-9 and the
Shapiro-Wilk p-values to 1e-6.

## Citation

The methodology comes from Demirhan (2024), *Assessing Data Quality Management
Issues in Open-Sourced Data Sets with Statistical Methodology*, MSc
dissertation, University of Greenwich
([PDF](https://halukdemirhan.com/assets/msc-thesis-haluk-demirhan-public.pdf)).
The R package is archived at
[doi:10.5281/zenodo.22064234](https://doi.org/10.5281/zenodo.22064234).

MIT licence.
