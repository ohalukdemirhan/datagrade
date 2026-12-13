"""The fifteen ISO/IEC 25012 quality properties as ISO/IEC 25024-style ratios.

Every measure is ``X = A / B`` over counted data items: A counts the items that
satisfy the property, B the items for which the property is *defined at all*.
B is where the metadata lives. Nine of the fifteen have a B that cannot be
counted without a declared expectation, which is what :class:`Spec` supplies,
and they report as not applicable without one rather than being approximated.
"""

from __future__ import annotations

import math
import re

import numpy as np
import pandas as pd

from ._utils import (as_float, chr_cols, clamp, date_cols, date_days, is_factor,
                     is_numeric, r_character)

CHARACTERISTICS = ("accuracy", "completeness", "consistency", "credibility", "currentness")

_EPOCH = pd.Timestamp("1970-01-01")


def _measure(code, prop, characteristic, a=math.nan, b=math.nan, note=None):
    applicable = not math.isnan(b) and b > 0
    return {
        "code": code, "property": prop, "characteristic": characteristic,
        "value": clamp(a / b) if applicable else math.nan,
        "a": float(a) if applicable else math.nan,
        "b": float(b) if applicable else math.nan,
        "applicable": applicable,
        "note": note,
    }


def _present(s: pd.Series) -> pd.Series:
    return s[s.notna()]


def _as_text(values: pd.Series) -> pd.Series:
    if is_factor(values):
        values = values.astype(object)
    return values


def _is_null_equivalent(values: pd.Series, null_equivalents) -> np.ndarray:
    if not null_equivalents:
        return np.zeros(len(values), dtype=bool)
    lowered = {str(v).lower() for v in null_equivalents}
    text = pd.Series(r_character(values.tolist()), index=values.index)
    return text.str.strip(" \t\r\n").str.lower().isin(lowered).to_numpy()


def format_signature(values: pd.Series) -> pd.Series:
    """The shape of a value with its content removed: digit runs become 9,
    letter runs A. "2024-01-15" and "1999-12-31" share "9-9-9"."""
    s = pd.Series(r_character(values.tolist()), index=values.index).str.strip(" \t\r\n")
    s = s.str.replace(r"[0-9]+", "9", regex=True)
    s = s.str.replace(r"[^\W\d_]+", "A", regex=True)
    return s.str.replace(r"[ \t\n\r\f\v]+", " ", regex=True)


def _has_discernible_format(sigs: pd.Series, values: pd.Series) -> bool:
    # Free text has no format to conform to; such columns are excluded from the
    # denominator rather than scored near zero.
    return sigs.nunique() <= max(3, math.ceil(0.05 * values.nunique()))


def _missing_cells(data, cols, unparsed):
    m = data[cols].isna().to_numpy(copy=True)
    for k, name in enumerate(cols):
        if name in unparsed:
            m[unparsed[name]["rows"], k] = False
    return m


def _required(data, spec):
    req = spec.required if spec.required is not None else list(data.columns)
    return [c for c in req if c in data.columns]


# ---------------------------------------------------------------- completeness

def m_comp_reg(data, spec, unparsed):
    cols = _required(data, spec)
    if not cols or len(data) == 0:
        return _measure("COMP_REG", "Record completeness", "completeness",
                        note="no required columns present")
    complete = _missing_cells(data, cols, unparsed).sum(axis=1) == 0
    return _measure("COMP_REG", "Record completeness", "completeness",
                    a=complete.sum(), b=len(data))


def m_comp_val_esp(data, spec, unparsed):
    cols = _required(data, spec)
    if not cols or len(data) == 0:
        return _measure("COMP_VAL_ESP", "Data value completeness", "completeness",
                        note="no required columns present")
    total = len(data) * len(cols)
    return _measure("COMP_VAL_ESP", "Data value completeness", "completeness",
                    a=total - _missing_cells(data, cols, unparsed).sum(), b=total)


def m_comp_fich(data, spec):
    if spec.expected_records is None:
        return _measure("COMP_FICH", "File completeness", "completeness",
                        note="needs spec.expected_records")
    return _measure("COMP_FICH", "File completeness", "completeness",
                    a=len(data), b=spec.expected_records)


def m_fal_comp_fich(data, spec):
    text = set(chr_cols(data))
    cols = [c for c in _required(data, spec) if c in text]
    if not cols or not spec.null_equivalents:
        note = "no text columns to inspect" if not cols else "null-equivalent list is empty"
        return _measure("FAL_COMP_FICH", "False completeness of file", "completeness", note=note)
    present = false = 0
    for c in cols:
        vals = _present(data[c])
        present += len(vals)
        false += int(_is_null_equivalent(vals, spec.null_equivalents).sum())
    return _measure("FAL_COMP_FICH", "False completeness of file", "completeness",
                    a=present - false, b=present)


# ---------------------------------------------------------------- accuracy

def m_exac_sint(data, spec):
    patterns, domains = spec.patterns or {}, spec.domains or {}
    cols = [c for c in dict.fromkeys([*patterns, *domains]) if c in data.columns]
    if not cols:
        return _measure("EXAC_SINT", "Syntactic accuracy", "accuracy",
                        note="needs spec.patterns or spec.domains")
    a = b = 0
    for c in cols:
        vals = _present(_as_text(data[c]))
        if vals.empty:
            continue
        ok = np.ones(len(vals), dtype=bool)
        if c in patterns:
            rx = re.compile(patterns[c])
            ok &= np.array([bool(rx.search(v)) for v in r_character(vals.tolist())])
        if c in domains:
            ok &= vals.isin(list(domains[c])).to_numpy()
        a += int(ok.sum())
        b += len(vals)
    return _measure("EXAC_SINT", "Syntactic accuracy", "accuracy", a=a, b=b)


def m_ran_exac(data, spec):
    ranges = spec.ranges or {}
    cols = [c for c in ranges if c in data.columns and is_numeric(data[c])]
    if not cols:
        return _measure("RAN_EXAC", "Accuracy range", "accuracy",
                        note="needs spec.ranges on numeric columns")
    a = b = 0
    for c in cols:
        v = as_float(data[c])
        v = v[~np.isnan(v)]
        lo, hi = ranges[c]
        a += int(((v >= lo) & (v <= hi)).sum())
        b += v.size
    return _measure("RAN_EXAC", "Accuracy range", "accuracy", a=a, b=b)


def m_exac_seman(data, spec):
    if spec.reference is None:
        return _measure("EXAC_SEMAN", "Semantic accuracy", "accuracy",
                        note="needs spec.reference and spec.reference_key")
    key = list(spec.reference_key)
    if not all(k in data.columns for k in key):
        return _measure("EXAC_SEMAN", "Semantic accuracy", "accuracy",
                        note="reference key absent from the data")
    compare = [c for c in data.columns if c in spec.reference.columns and c not in key]
    if not compare:
        return _measure("EXAC_SEMAN", "Semantic accuracy", "accuracy",
                        note="no columns shared with the reference")
    # Joined on the declared key, so only records the reference knows about
    # enter the denominator: a record with no counterpart is unverifiable, not
    # inaccurate.
    joined = data[key + compare].merge(spec.reference[key + compare], on=key,
                                       suffixes=(".dg", ".ref"))
    if joined.empty:
        return _measure("EXAC_SEMAN", "Semantic accuracy", "accuracy",
                        note="no records matched the reference")
    a = b = 0
    for c in compare:
        got, want = _as_text(joined[c + ".dg"]), _as_text(joined[c + ".ref"])
        checkable = (got.notna() & want.notna()).to_numpy()
        a += int((got[checkable].to_numpy() == want[checkable].to_numpy()).sum())
        b += int(checkable.sum())
    return _measure("EXAC_SEMAN", "Semantic accuracy", "accuracy", a=a, b=b)


# ---------------------------------------------------------------- consistency

def m_ries_inco(consistency, vif_threshold):
    v = consistency["vif"]
    if v.empty:
        return _measure("RIES_INCO", "Risk of inconsistency", "consistency",
                        note="fewer than two usable numeric columns")
    # A column whose variance is largely explained by the others carries no
    # independent content and is counted as at risk. A proxy, not a
    # contradiction count, and the one consistency measure needing no rules.
    return _measure("RIES_INCO", "Risk of inconsistency", "consistency",
                    a=int((v <= vif_threshold).sum()), b=len(v))


def m_cons_form(data, spec, unparsed):
    cols = chr_cols(data)
    formats = spec.formats or {}
    date_a = date_b = 0
    # Values that failed to parse in a date column are the format
    # inconsistencies this measure exists to find.
    for c in unparsed:
        if c in data.columns:
            n_ok = int(data[c].notna().sum())
            date_a += n_ok
            date_b += n_ok + len(unparsed[c]["rows"])
    if not cols and date_b == 0:
        return _measure("CONS_FORM", "Format consistency", "consistency",
                        note="no text columns to inspect")
    a, b, skipped = date_a, date_b, []
    for c in cols:
        vals = _present(_as_text(data[c]))
        if vals.empty:
            continue
        if c in formats:
            rx = re.compile(formats[c])
            a += sum(bool(rx.search(v)) for v in r_character(vals.tolist()))
            b += len(vals)
            continue
        sigs = format_signature(vals)
        if not _has_discernible_format(sigs, vals):
            skipped.append(c)
            continue
        # Measured against the column's own dominant shape: is the column
        # internally consistent, not does it match an external rule.
        a += int(sigs.value_counts().max())
        b += len(vals)
    note = f"free-text columns excluded: {', '.join(map(str, skipped))}" if skipped else None
    return _measure("CONS_FORM", "Format consistency", "consistency", a=a, b=b, note=note)


def m_int_ref(data, spec):
    fks = spec.foreign_keys or {}
    cols = [c for c in fks if c in data.columns]
    if not cols:
        return _measure("INT_REF", "Referential integrity", "consistency",
                        note="needs spec.foreign_keys")
    a = b = 0
    for c in cols:
        fk = fks[c]
        if isinstance(fk, dict) and fk.get("data") is not None:
            permitted = _as_text(fk["data"][fk.get("column") or c]).tolist()
        else:
            permitted = list(fk)
        vals = _present(_as_text(data[c]))
        a += int(vals.isin(permitted).sum())
        b += len(vals)
    return _measure("INT_REF", "Referential integrity", "consistency", a=a, b=b)


def _propagate_missing(data, rule: str, result: pd.Series) -> pd.Series:
    """A rule over a missing value is unknown, not false, as in R.

    pandas compares NaN and NaT as False, which would count every record with a
    missing operand as a violation. Records where a column the expression names
    is missing are set to NA instead and leave the denominator.
    """
    names = set(re.findall(r"`([^`]+)`|\b([A-Za-z_][A-Za-z0-9_]*)\b", rule))
    cols = {a or b for a, b in names} & set(map(str, data.columns))
    if not cols or len(result) != len(data):
        return result
    unknown = data[sorted(cols)].isna().any(axis=1).to_numpy()
    if not unknown.any():
        return result
    out = result.astype(object).copy()
    out[unknown] = None
    return out


def m_cons_seman(data, spec):
    rules = spec.rules or {}
    if not rules:
        return _measure("CONS_SEMAN", "Semantic consistency", "consistency",
                        note="needs spec.rules")
    a = b = 0
    failed = []
    for name, rule in rules.items():
        try:
            result = data.eval(rule) if isinstance(rule, str) else rule(data)
            result = pd.Series(result)
            if isinstance(rule, str):
                result = _propagate_missing(data, rule, result)
            if len(result) == 1 and len(data) != 1:
                result = pd.Series(np.repeat(result.iloc[0], len(data)))
            if not (pd.api.types.is_bool_dtype(result.dtype) or result.dropna().map(
                    lambda v: isinstance(v, (bool, np.bool_))).all()):
                raise TypeError("rule did not return booleans")
        except Exception:  # noqa: BLE001 - a rule that cannot run is a spec error
            # A rule naming a column the data lacks is a specification error, not
            # a data failure: excluded from the denominator and reported.
            failed.append(name)
            continue
        evaluable = result.notna().to_numpy()
        a += int(result[evaluable].astype(bool).sum())
        b += int(evaluable.sum())
    note = f"rules that could not be evaluated: {', '.join(failed)}" if failed else None
    return _measure("CONS_SEMAN", "Semantic consistency", "consistency", a=a, b=b, note=note)


# ---------------------------------------------------------------- credibility

def m_cred_val_dat(data, spec):
    ranges, domains = spec.credible_ranges or {}, spec.credible_domains or {}
    cols = [c for c in dict.fromkeys([*ranges, *domains]) if c in data.columns]
    if not cols:
        return _measure("CRED_VAL_DAT", "Data values credibility", "credibility",
                        note="needs spec.credible_ranges or spec.credible_domains")
    a = b = 0
    for c in cols:
        vals = _present(data[c])
        if vals.empty:
            continue
        ok = np.ones(len(vals), dtype=bool)
        if c in ranges and is_numeric(vals):
            lo, hi = ranges[c]
            v = as_float(vals)
            ok &= (v >= lo) & (v <= hi)
        if c in domains:
            ok &= _as_text(vals).isin(list(domains[c])).to_numpy()
        a += int(ok.sum())
        b += len(vals)
    return _measure("CRED_VAL_DAT", "Data values credibility", "credibility", a=a, b=b)


def m_cred_fuen(data, spec):
    trust = {k: v for k, v in (spec.source_trust or {}).items() if k in data.columns}
    if not trust or spec.trusted_sources is None:
        return _measure("CRED_FUEN", "Source credibility", "credibility",
                        note="needs spec.source_trust and spec.trusted_sources")
    trusted = set(spec.trusted_sources)

    def ok(s):
        return all(x in trusted for x in ([s] if isinstance(s, str) else s))

    return _measure("CRED_FUEN", "Source credibility", "credibility",
                    a=sum(ok(s) for s in trust.values()), b=len(trust))


# ---------------------------------------------------------------- currentness

def _currentness_cols(data, spec):
    dates = date_cols(data)
    if spec.update_column is not None:
        return [c for c in dates if c == spec.update_column]
    return dates


def _as_of_days(spec):
    return (pd.Timestamp(spec.as_of) - _EPOCH).days


def m_conv_act(data, spec):
    cols = _currentness_cols(data, spec)
    if not cols:
        return _measure("CONV_ACT", "Timeliness of update", "currentness", note="no date columns")
    a = b = 0
    today = _as_of_days(spec)
    for c in cols:
        days = date_days(data[c])
        days = days[~np.isnan(days)]
        age = today - days
        # Future-dated records are impossible, not fresh.
        a += int(((age >= 0) & (age <= spec.max_age)).sum())
        b += days.size
    return _measure("CONV_ACT", "Timeliness of update", "currentness", a=a, b=b)


def m_frec_act(data, spec):
    if spec.update_interval is None:
        return _measure("FREC_ACT", "Update frequency", "currentness",
                        note="needs spec.update_interval")
    cols = _currentness_cols(data, spec)
    if not cols:
        return _measure("FREC_ACT", "Update frequency", "currentness",
                        note="no date column to measure intervals on")
    a = b = 0
    for c in cols:
        days = np.unique(date_days(data[c]))
        days = days[~np.isnan(days)]
        if days.size < 2:
            continue
        gaps = np.diff(days)
        a += int((gaps <= spec.update_interval).sum())
        b += gaps.size
    return _measure("FREC_ACT", "Update frequency", "currentness", a=a, b=b,
                    note="fewer than two distinct update dates" if b == 0 else None)


# ---------------------------------------------------------------- aggregation

def measure_table(data, spec, consistency, vif_threshold, unparsed=None) -> pd.DataFrame:
    unparsed = unparsed or {}
    ms = [
        m_comp_reg(data, spec, unparsed), m_comp_val_esp(data, spec, unparsed),
        m_comp_fich(data, spec), m_fal_comp_fich(data, spec),
        m_exac_sint(data, spec), m_exac_seman(data, spec), m_ran_exac(data, spec),
        m_int_ref(data, spec), m_ries_inco(consistency, vif_threshold),
        m_cons_seman(data, spec), m_cons_form(data, spec, unparsed),
        m_cred_val_dat(data, spec), m_cred_fuen(data, spec),
        m_frec_act(data, spec), m_conv_act(data, spec),
    ]
    order = {c: i for i, c in enumerate(CHARACTERISTICS)}
    ms.sort(key=lambda m: order[m["characteristic"]])
    return pd.DataFrame(ms, columns=["code", "property", "characteristic", "value",
                                     "a", "b", "applicable", "note"])


def characteristic_scores(measures: pd.DataFrame) -> dict[str, float]:
    """Unweighted mean of the applicable properties under each characteristic.

    ISO/IEC 25024 defines the measures but not how they combine, so this
    aggregation is the package's choice. Properties that do not apply are
    dropped, never scored zero.
    """
    out = {}
    for ch in CHARACTERISTICS:
        vals = measures.loc[(measures["characteristic"] == ch) & measures["applicable"], "value"]
        out[ch] = float(vals.mean()) if len(vals) else math.nan
    return out


def overall_score(scores: dict[str, float], weights: dict[str, float]) -> float:
    usable = {k: v for k, v in scores.items() if not math.isnan(v)}
    if not usable:
        return math.nan
    w = {k: float(weights.get(k, 0) or 0) for k in usable}
    if sum(w.values()) == 0:
        return sum(usable.values()) / len(usable)
    return sum(usable[k] * w[k] for k in usable) / sum(w.values())
