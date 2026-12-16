"""Declare what the data is supposed to look like.

Nine of the fifteen ISO/IEC 25012 quality properties cannot be computed from a
table alone, because their denominator counts *the data items for which an
expectation is defined*, and an expectation is something a person declares, not
something a data set contains. :class:`Spec` is where those declarations go.
"""

from __future__ import annotations

import datetime as _dt
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping, Sequence, Union

import pandas as pd

#: Values that occupy a cell without carrying information. Kept short on
#: purpose: each entry can be a legitimate value in some data set, and a false
#: positive silently lowers a completeness score. Matching is case-insensitive
#: and after whitespace trimming.
NULL_EQUIVALENTS: tuple[str, ...] = (
    "", "-", "--", "?", ".", "n/a", "na", "n.a.", "nan", "nil", "none",
    "null", "unknown", "unspecified", "missing", "not applicable",
    "not available", "-999", "-9999", "9999",
)

Rule = Union[str, Callable[[pd.DataFrame], Any]]


def _days(x, arg):
    if x is None:
        return None
    if isinstance(x, (_dt.timedelta, pd.Timedelta)):
        return pd.Timedelta(x).total_seconds() / 86400.0
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not x > 0:
        raise ValueError(f"`{arg}` must be a positive number of days or a timedelta.")
    return float(x)


@dataclass
class Spec:
    """Expectations that switch on the specification-dependent measures.

    Every field is optional. Each one supplied switches on the measures that
    depend on it; each one left out leaves those measures reported as *not
    applicable* rather than guessed at.

    Parameters
    ----------
    required
        Columns that must be populated. Drives record completeness
        (``COMP_REG``) and data value completeness (``COMP_VAL_ESP``).
        Defaults to every column.
    expected_records
        Expected number of records in a complete file (``COMP_FICH``).
    null_equivalents
        Strings that are present but semantically empty (``FAL_COMP_FICH``).
        A conservative default list is used when absent; pass ``[]`` to
        disable the check.
    patterns, domains
        Per-column regular expression and permitted value set
        (``EXAC_SINT``).
    ranges
        Per-column declared ``(min, max)`` interval (``RAN_EXAC``).
    reference, reference_key
        A data frame of known-correct values and the columns joining it to the
        data (``EXAC_SEMAN``).
    foreign_keys
        Per-column permitted value set, either a sequence of values or
        ``{"data": frame, "column": name}`` (``INT_REF``).
    rules
        Named record-level rules, each a ``DataFrame.eval`` expression such as
        ``"start <= end"`` or a callable taking the frame and returning a
        boolean Series (``CONS_SEMAN``).
    formats
        Per-column required format as a regular expression (``CONS_FORM``).
    credible_ranges, credible_domains
        Per-column believable interval and value set (``CRED_VAL_DAT``).
    source_trust, trusted_sources
        Provenance of each column and the sources deemed credible
        (``CRED_FUEN``).
    update_column
        Column carrying the update timestamp for the currentness measures.
    update_interval
        Longest acceptable gap between updates, days or a timedelta
        (``FREC_ACT``).
    max_age
        Longest acceptable record age, days or a timedelta (``CONV_ACT``).
        Defaults to ten years.
    as_of
        Date the assessment is made relative to. Defaults to today.
    """

    required: Sequence[str] | None = None
    expected_records: int | None = None
    null_equivalents: Sequence[str] | None = None
    patterns: Mapping[str, str] | None = None
    domains: Mapping[str, Sequence[Any]] | None = None
    ranges: Mapping[str, Sequence[float]] | None = None
    reference: pd.DataFrame | None = None
    reference_key: Sequence[str] | None = None
    foreign_keys: Mapping[str, Any] | None = None
    rules: Mapping[str, Rule] | None = None
    formats: Mapping[str, str] | None = None
    credible_ranges: Mapping[str, Sequence[float]] | None = None
    credible_domains: Mapping[str, Sequence[Any]] | None = None
    source_trust: Mapping[str, Any] | None = None
    trusted_sources: Sequence[str] | None = None
    update_column: str | None = None
    update_interval: float | _dt.timedelta | None = None
    max_age: float | _dt.timedelta = 3652.5
    as_of: _dt.date = field(default_factory=_dt.date.today)

    def __post_init__(self):
        if isinstance(self.trusted_sources, str):
            self.trusted_sources = [self.trusted_sources]
        if isinstance(self.required, str):
            self.required = [self.required]
        if self.required is not None:
            self.required = list(self.required)
        if self.expected_records is not None and (
            isinstance(self.expected_records, bool)
            or not isinstance(self.expected_records, (int, float))
            or not self.expected_records > 0
        ):
            raise ValueError("`expected_records` must be a single positive number.")
        self.null_equivalents = list(
            NULL_EQUIVALENTS if self.null_equivalents is None else self.null_equivalents
        )
        for name in ("patterns", "formats"):
            value = self._named(name)
            for col, rx in (value or {}).items():
                if not isinstance(rx, str):
                    raise ValueError(f"`{name}['{col}']` must be a single regular expression.")
                try:
                    re.compile(rx)
                except re.error as e:
                    raise ValueError(
                        f"`{name}['{col}']` is not a valid regular expression: {e}"
                    ) from None
        for name in ("ranges", "credible_ranges"):
            value = self._named(name)
            bad = [
                c for c, r in (value or {}).items()
                if not (len(r) == 2 and all(isinstance(v, (int, float)) for v in r) and r[0] <= r[1])
            ]
            if bad:
                raise ValueError(
                    f"Every entry of `{name}` must be (min, max) with min <= max. Offending: {bad}"
                )
        for name in ("domains", "credible_domains", "foreign_keys"):
            self._named(name)
        if self.reference is not None:
            if not isinstance(self.reference, pd.DataFrame):
                raise ValueError("`reference` must be a data frame of known-correct values.")
            if not self.reference_key:
                raise ValueError("`reference_key` must name the columns joining `reference` to the data.")
            if isinstance(self.reference_key, str):
                self.reference_key = [self.reference_key]
            missing = [k for k in self.reference_key if k not in self.reference.columns]
            if missing:
                raise ValueError(f"`reference` has no column(s) {missing}.")
        rules = self._named("rules")
        if rules:
            bad = [k for k, r in rules.items() if not (isinstance(r, str) or callable(r))]
            if bad:
                raise ValueError(
                    "Every entry of `rules` must be an expression string such as "
                    f"'start <= end' or a callable. Offending: {bad}"
                )
        self.update_interval = _days(self.update_interval, "update_interval")
        self.max_age = _days(self.max_age, "max_age")
        self.as_of = pd.Timestamp(self.as_of).date()

    def _named(self, name):
        value = getattr(self, name)
        if value is None:
            return None
        if not isinstance(value, Mapping) or not all(isinstance(k, str) and k for k in value):
            raise ValueError(f"`{name}` must be a mapping, one entry per column.")
        return value

    def declared(self) -> dict[str, Any]:
        """What has been declared, for printing and comparison."""
        out = {
            "required columns": self.required,
            "expected records": self.expected_records,
            "patterns": list(self.patterns or {}),
            "domains": list(self.domains or {}),
            "ranges": list(self.ranges or {}),
            "reference source": (
                f"{len(self.reference)} rows keyed on {', '.join(self.reference_key)}"
                if self.reference is not None else None
            ),
            "foreign keys": list(self.foreign_keys or {}),
            "rules": list(self.rules or {}),
            "formats": list(self.formats or {}),
            "credible ranges": list(self.credible_ranges or {}),
            "credible domains": list(self.credible_domains or {}),
            "source trust": list(self.source_trust or {}),
            "update column": self.update_column,
            "update interval": f"{self.update_interval:g} days" if self.update_interval else None,
        }
        return {k: v for k, v in out.items() if v not in (None, [], "")}

    def __str__(self) -> str:
        lines = ["Data quality specification"]
        declared = self.declared()
        if not declared:
            lines.append("  Nothing declared. Only the zero-configuration measures will be computed.")
        for k, v in declared.items():
            lines.append(f"  * {k}: {', '.join(map(str, v)) if isinstance(v, list) else v}")
        lines.append(f"  Maximum record age {self.max_age:g} days, assessed as of {self.as_of}.")
        return "\n".join(lines)

    @classmethod
    def from_dict(cls, d: Mapping[str, Any]) -> "Spec":
        """Build a spec from plain data, e.g. a JSON file. Rules are expression strings."""
        d = dict(d)
        if "reference" in d and isinstance(d["reference"], str):
            from .io import read_table
            d["reference"] = read_table(d["reference"])
        for k, v in list((d.get("foreign_keys") or {}).items()):
            if isinstance(v, Mapping) and isinstance(v.get("data"), str):
                from .io import read_table
                d["foreign_keys"][k] = {"data": read_table(v["data"]), "column": v.get("column")}
        return cls(**d)
