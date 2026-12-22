"""Command line: ``datagrade data.csv`` and ``datagrade compare old.csv new.csv``."""

from __future__ import annotations

import argparse
import json
import math
import sys

from . import __version__
from .assess import assess
from .compare import compare
from .spec import Spec


def _spec(path):
    if not path:
        return None
    with open(path, encoding="utf-8") as fh:
        return Spec.from_dict(json.load(fh))


def _common(p):
    p.add_argument("--spec", help="JSON file declaring expectations (see datagrade.Spec)")
    p.add_argument("--outlier-method", choices=["z_score", "iqr"], default="z_score")
    p.add_argument("--json", action="store_true", help="print machine-readable JSON")


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "compare":
        p = argparse.ArgumentParser(prog="datagrade compare",
                                    description="Compare two deliveries of the same data set.")
        p.add_argument("old")
        p.add_argument("new")
        p.add_argument("--tolerance", type=float, default=0.01)
        p.add_argument("--fail-on-decline", action="store_true",
                       help="exit with status 1 if the overall score declined")
        _common(p)
        a = p.parse_args(argv[1:])
        from .io import read_table
        cmp = compare(read_table(a.old), read_table(a.new), spec=_spec(a.spec),
                      tolerance=a.tolerance, outlier_method=a.outlier_method)
        if a.json:
            print(cmp.measures.to_json(orient="records", indent=2))
        else:
            print(cmp)
        return 1 if a.fail_on_decline and cmp.overall.iloc[0]["status"] == "declined" else 0

    p = argparse.ArgumentParser(
        prog="datagrade",
        description="Score a data file on the ISO/IEC 25012 data quality model. "
                    "Run `datagrade compare OLD NEW` to compare two versions.")
    p.add_argument("path", help=".csv, .tsv, .txt, .xlsx or .parquet file")
    p.add_argument("--min-score", type=float,
                   help="exit with status 1 if the overall score is below this (0-1)")
    p.add_argument("--version", action="version", version=f"datagrade {__version__}")
    _common(p)
    a = p.parse_args(argv)
    report = assess(path=a.path, spec=_spec(a.spec), outlier_method=a.outlier_method)
    print(json.dumps(report.to_dict(), indent=2, default=str) if a.json else report)
    if a.min_score is not None and (math.isnan(report.overall) or report.overall < a.min_score):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
