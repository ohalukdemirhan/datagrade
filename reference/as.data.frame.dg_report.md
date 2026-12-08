# Coerce a quality report to a one-row data frame

Convenient for assessing many files and stacking the results.

## Usage

``` r
# S3 method for class 'dg_report'
as.data.frame(x, row.names = NULL, optional = FALSE, ...)
```

## Arguments

- x:

  A \`dg_report\`.

- row.names:

  Passed to \[base::as.data.frame()\].

- optional:

  Passed to \[base::as.data.frame()\].

- ...:

  Unused.

## Value

A one-row data frame.

## Examples

``` r
reports <- lapply(list(iris = iris, airquality = airquality),
                  dg_assess, verbose = FALSE)
do.call(rbind, lapply(reports, as.data.frame))
#>                          source rows columns accuracy completeness consistency
#> iris       in-memory data frame  150       5       NA      1.00000       0.625
#> airquality in-memory data frame  153       6       NA      0.83878       1.000
#>            credibility currentness overall plausibility n_measures_applicable
#> iris                NA          NA 0.81250    0.9983333                     5
#> airquality          NA          NA 0.91939    0.9977117                     3
#>            n_missing n_duplicates n_outliers n_redundant_pairs elapsed_seconds
#> iris               0            1          1                 3      0.01962066
#> airquality        44            0          2                 2      0.01770496
```
