# Print a quality report

Print a quality report

## Usage

``` r
# S3 method for class 'dg_report'
print(x, ...)
```

## Arguments

- x:

  A \`dg_report\`.

- ...:

  Unused.

## Value

\`x\`, invisibly.

## Examples

``` r
report <- dg_assess(iris, verbose = FALSE)
print(report)
#> 
#> ── Data quality report ─────────────────────────────────────────────────────────
#> Source: in-memory data frame
#> Size: 150 rows x 5 columns
#> Elapsed: 0.01s
#> 
#> ── ISO/IEC 25012 characteristics ──
#> 
#> • accuracy: not applicable (0/3 measures)
#> • completeness: 1.000 (100%) - good (3/4 measures)
#> • consistency: 0.625 (62.5%) - serious (2/4 measures)
#> • credibility: not applicable (0/2 measures)
#> • currentness: not applicable (0/2 measures)
#> 
#> Overall: 0.812 (81.2%) - warning
#> 
#> Not ISO: plausibility 0.998 (99.8%) - outliers against a derived interval,
#> excluded from the overall score.
#> 
#> ℹ 10 of 15 measures need a declared expectation. See `report$measures` and `dg_spec()`.
#> 
#> ── Findings ──
#> 
#> • Missing values: 0 across 0 columns
#> • Duplicate rows: 1 (0.67%)
#> • Outliers (z_score): 1 of 600 numeric values
#> • No identifier column detected
#> • Redundant pairs above |r| > 0.5: 3 (strongest Petal.Length~Petal.Width at
#> 0.96)
#> • Suggested to drop: Petal.Length and Petal.Width
#> • VIF above 5: Sepal.Length, Petal.Length, and Petal.Width
#> • Non-normal columns (Shapiro-Wilk p < 0.05): Sepal.Length, Petal.Length, and
#> Petal.Width
#> 
#> ℹ `summary()` for tables, `dg_plots()` for figures.
```
