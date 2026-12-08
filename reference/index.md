# Package index

## Assess and compare

- [`dg_assess()`](https://ohalukdemirhan.github.io/datagrade/reference/dg_assess.md)
  [`data_quality_assessment()`](https://ohalukdemirhan.github.io/datagrade/reference/dg_assess.md)
  : Assess the quality of a data set
- [`dg_spec()`](https://ohalukdemirhan.github.io/datagrade/reference/dg_spec.md)
  : Declare what the data is supposed to look like
- [`dg_compare()`](https://ohalukdemirhan.github.io/datagrade/reference/dg_compare.md)
  [`as.data.frame(`*`<dg_comparison>`*`)`](https://ohalukdemirhan.github.io/datagrade/reference/dg_compare.md)
  : Compare two deliveries of the same data set

## Reports

- [`print(`*`<dg_report>`*`)`](https://ohalukdemirhan.github.io/datagrade/reference/print.dg_report.md)
  : Print a quality report
- [`summary(`*`<dg_report>`*`)`](https://ohalukdemirhan.github.io/datagrade/reference/summary.dg_report.md)
  : Tabular summary of a quality report
- [`as.data.frame(`*`<dg_report>`*`)`](https://ohalukdemirhan.github.io/datagrade/reference/as.data.frame.dg_report.md)
  : Coerce a quality report to a one-row data frame
- [`print(`*`<dg_comparison>`*`)`](https://ohalukdemirhan.github.io/datagrade/reference/print.dg_comparison.md)
  : Print a comparison of two deliveries

## Plots

- [`dg_plots()`](https://ohalukdemirhan.github.io/datagrade/reference/dg_plots.md)
  [`plot(`*`<dg_report>`*`)`](https://ohalukdemirhan.github.io/datagrade/reference/dg_plots.md)
  : Figures for a quality report
- [`dg_save_plots()`](https://ohalukdemirhan.github.io/datagrade/reference/dg_save_plots.md)
  : Save every report figure to a directory
- [`theme_dg()`](https://ohalukdemirhan.github.io/datagrade/reference/theme_dg.md)
  : A recessive ggplot2 theme for quality-report figures

## Diagnostics

- [`detect_data_types()`](https://ohalukdemirhan.github.io/datagrade/reference/detect_data_types.md)
  : Detect the semantic type of every column
- [`check_unique_identifiers()`](https://ohalukdemirhan.github.io/datagrade/reference/check_unique_identifiers.md)
  : Identify columns that could serve as a unique key
- [`detect_duplicates()`](https://ohalukdemirhan.github.io/datagrade/reference/detect_duplicates.md)
  : Count duplicate rows
- [`validate_dates()`](https://ohalukdemirhan.github.io/datagrade/reference/validate_dates.md)
  : Check date columns for impossible and stale values
- [`calculate_consistency_score()`](https://ohalukdemirhan.github.io/datagrade/reference/calculate_consistency_score.md)
  : Consistency score from multicollinearity
- [`clean_text_columns()`](https://ohalukdemirhan.github.io/datagrade/reference/clean_text_columns.md)
  : Normalise text columns without destroying information
- [`analyze_missing_data_patterns()`](https://ohalukdemirhan.github.io/datagrade/reference/analyze_missing_data_patterns.md)
  : Summarise missing-data patterns
- [`impute_missing_values()`](https://ohalukdemirhan.github.io/datagrade/reference/impute_missing_values.md)
  : Impute missing numeric values
- [`detect_outliers()`](https://ohalukdemirhan.github.io/datagrade/reference/detect_outliers.md)
  : Detect outliers in numeric columns
- [`flag_anomalies_in_relationships()`](https://ohalukdemirhan.github.io/datagrade/reference/flag_anomalies_in_relationships.md)
  : Flag rows whose variable relationships look anomalous
- [`analyze_distribution()`](https://ohalukdemirhan.github.io/datagrade/reference/analyze_distribution.md)
  : Assess the distribution of every numeric column
- [`analyze_correlation()`](https://ohalukdemirhan.github.io/datagrade/reference/analyze_correlation.md)
  : Correlation matrix, optionally per category
- [`flag_redundant_columns()`](https://ohalukdemirhan.github.io/datagrade/reference/flag_redundant_columns.md)
  : Flag redundant columns by pairwise correlation
- [`dg_vif()`](https://ohalukdemirhan.github.io/datagrade/reference/dg_vif.md)
  : Variance inflation factors

## Package

- [`datagrade`](https://ohalukdemirhan.github.io/datagrade/reference/datagrade-package.md)
  [`datagrade-package`](https://ohalukdemirhan.github.io/datagrade/reference/datagrade-package.md)
  : datagrade: scored data quality assessment for open data sets
