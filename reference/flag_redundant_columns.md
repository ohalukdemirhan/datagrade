# Flag redundant columns by pairwise correlation

Flag redundant columns by pairwise correlation

## Usage

``` r
flag_redundant_columns(data, correlation_threshold = 0.5)
```

## Arguments

- data:

  A data frame.

- correlation_threshold:

  Absolute correlation above which a pair is considered redundant.

## Value

A list with the correlation matrix, a data frame of offending pairs, and
the columns proposed for removal.

## Examples

``` r
flag_redundant_columns(iris, 0.9)$columns
#> [1] "Petal.Length"
```
