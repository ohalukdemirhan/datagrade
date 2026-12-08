# Tabular summary of a quality report

Tabular summary of a quality report

## Usage

``` r
# S3 method for class 'dg_report'
summary(object, ...)
```

## Arguments

- object:

  A \`dg_report\`.

- ...:

  Unused.

## Value

A list of data frames: \`scores\`, \`measures\`, \`columns\`,
\`redundant_pairs\` and \`distribution\`.

## Examples

``` r
report <- dg_assess(airquality, verbose = FALSE)
tables <- summary(report)
tables$scores
#>   characteristic   score percent           band weight
#> 1       accuracy      NA      NA not applicable      1
#> 2   completeness 0.83878    83.9        warning      1
#> 3    consistency 1.00000   100.0           good      1
#> 4    credibility      NA      NA not applicable      1
#> 5    currentness      NA      NA not applicable      1
#> 6        overall 0.91939    91.9           good     NA
head(tables$columns)
#>    column    type n_missing       rate n_outliers      vif
#> 1   Ozone Numeric        37 0.24183007          1 1.971330
#> 2 Solar.R Numeric         7 0.04575163          0 1.199437
#> 3    Wind Numeric         0 0.00000000          1 1.487277
#> 4    Temp Numeric         0 0.00000000          0 2.108764
#> 5   Month Numeric         0 0.00000000          0 1.290397
#> 6     Day Numeric         0 0.00000000          0 1.046289
```
