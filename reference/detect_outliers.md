# Detect outliers in numeric columns

Detect outliers in numeric columns

## Usage

``` r
detect_outliers(
  data,
  numeric_columns = NULL,
  method = c("z_score", "iqr"),
  category_column = NULL,
  threshold = 3
)
```

## Arguments

- data:

  A data frame.

- numeric_columns:

  Columns to test. Defaults to every numeric column.

- method:

  \`"z_score"\` (default) or \`"iqr"\`.

- category_column:

  Optional grouping column; outliers are then counted within each group.

- threshold:

  Z-score cut-off. Ignored by the IQR method, which uses the
  conventional 1.5 x IQR fence.

## Value

A list with the total count, the share of tested values that were
flagged, and a per-column breakdown.

## Examples

``` r
detect_outliers(iris)$total
#> [1] 1
```
