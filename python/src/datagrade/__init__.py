"""datagrade: zero-configuration data quality scores on the ISO/IEC 25012 model.

>>> import datagrade as dg
>>> report = dg.assess(df)
>>> report.scores, report.overall
"""

__version__ = "0.1.0"

from .assess import Report, assess
from .compare import Comparison, compare
from .io import read_table
from .measures import CHARACTERISTICS
from .profile import (check_unique_identifiers, clean_text_columns,
                      detect_data_types, detect_duplicates, validate_dates)
from .spec import NULL_EQUIVALENTS, Spec
from .stats import (analyze_correlation, analyze_distribution,
                    analyze_missing_data_patterns, calculate_consistency_score,
                    detect_outliers, flag_anomalies_in_relationships,
                    flag_redundant_columns, impute_missing_values, vif)

#: The dissertation's name for :func:`assess`, kept as an alias.
data_quality_assessment = assess

__all__ = [
    "CHARACTERISTICS", "Comparison", "NULL_EQUIVALENTS", "Report", "Spec",
    "analyze_correlation", "analyze_distribution", "analyze_missing_data_patterns",
    "assess", "calculate_consistency_score", "check_unique_identifiers",
    "clean_text_columns", "compare", "data_quality_assessment", "detect_data_types",
    "detect_duplicates", "detect_outliers", "flag_anomalies_in_relationships",
    "flag_redundant_columns", "impute_missing_values", "read_table", "validate_dates", "vif",
]
