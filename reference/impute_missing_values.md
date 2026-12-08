# Impute missing numeric values

Impute missing numeric values

## Usage

``` r
impute_missing_values(
  data,
  method = c("mean", "median", "none"),
  group_by = NULL
)
```

## Arguments

- data:

  A data frame.

- method:

  One of \`"mean"\`, \`"median"\` or \`"none"\`.

- group_by:

  Optional column name. When supplied, imputation is performed within
  each level of that column, falling back to the overall statistic for
  groups that are entirely missing.

## Value

The data frame with numeric \`NA\`s filled.

## Examples

``` r
colSums(is.na(impute_missing_values(airquality, "median")))
#>   Ozone Solar.R    Wind    Temp   Month     Day 
#>       0       0       0       0       0       0 
```
