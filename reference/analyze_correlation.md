# Correlation matrix, optionally per category

Correlation matrix, optionally per category

## Usage

``` r
analyze_correlation(data, category_column = NULL)
```

## Arguments

- data:

  A data frame.

- category_column:

  Optional grouping column.

## Value

A list with the overall correlation matrix and, if requested, one matrix
per group.

## Examples

``` r
analyze_correlation(iris, "Species")$overall
#>              Sepal.Length Sepal.Width Petal.Length Petal.Width
#> Sepal.Length    1.0000000  -0.1175698    0.8717538   0.8179411
#> Sepal.Width    -0.1175698   1.0000000   -0.4284401  -0.3661259
#> Petal.Length    0.8717538  -0.4284401    1.0000000   0.9628654
#> Petal.Width     0.8179411  -0.3661259    0.9628654   1.0000000
```
