# Check date columns for impossible and stale values

Check date columns for impossible and stale values

## Usage

``` r
validate_dates(data, stale_years = 10)
```

## Arguments

- data:

  A data frame.

- stale_years:

  Dates older than this many years are counted as stale.

## Value

A data frame with one row per date column: number of future dates,
number of stale dates, and the observed range.

## Examples

``` r
visits <- data.frame(
  id = 1:4,
  visit = as.Date(c("2024-03-01", "1990-06-15", "2099-01-01", NA))
)
validate_dates(visits)
#>   column n_future n_stale        min        max
#> 1  visit        1       1 1990-06-15 2099-01-01
```
