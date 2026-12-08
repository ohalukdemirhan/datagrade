# Variance inflation factors

Computed from the diagonal of the inverted correlation matrix, which is
algebraically identical to \`1 / (1 - R^2_j)\` — the definition given in
the dissertation — but costs \`O(p^3)\` in the number of columns and is
independent of the number of rows. Fitting \`p\` auxiliary regressions
instead, as the original implementation did through a dummy response, is
\`O(n p^2)\` and does not finish in reasonable time on millions of rows.

## Usage

``` r
dg_vif(data)
```

## Arguments

- data:

  A data frame or numeric matrix.

## Value

A named numeric vector of VIF values. Perfectly collinear columns are
reported as \`Inf\`.

## Examples

``` r
dg_vif(iris)
#> Sepal.Length  Sepal.Width Petal.Length  Petal.Width 
#>     7.072722     2.100872    31.261498    16.090175 
```
