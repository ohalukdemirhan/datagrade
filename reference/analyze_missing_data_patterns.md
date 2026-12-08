# Summarise missing-data patterns

Summarise missing-data patterns

## Usage

``` r
analyze_missing_data_patterns(data, high_threshold = 0.3)
```

## Arguments

- data:

  A data frame.

- high_threshold:

  Share of missing values above which a column or row is flagged as
  heavily incomplete.

## Value

A list with a per-column summary data frame, the names of heavily
incomplete columns, the count of heavily incomplete rows, and the number
of rows that are complete in every column.

## Examples

``` r
analyze_missing_data_patterns(airquality)$columns
#>    column n_missing       rate
#> 1   Ozone        37 0.24183007
#> 2 Solar.R         7 0.04575163
#> 3    Wind         0 0.00000000
#> 4    Temp         0 0.00000000
#> 5   Month         0 0.00000000
#> 6     Day         0 0.00000000
```
