# Consistency score from multicollinearity

Consistency score from multicollinearity

## Usage

``` r
calculate_consistency_score(data, vif_threshold = 5)
```

## Arguments

- data:

  A data frame.

- vif_threshold:

  VIF above which a column counts as inconsistent.

## Value

A list with the score as a ratio in \`\[0, 1\]\`, the VIF vector, and
the names of the offending columns.

## Examples

``` r
calculate_consistency_score(iris)$score
#> [1] 0.25
```
