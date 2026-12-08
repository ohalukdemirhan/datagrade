# Print a comparison of two deliveries

Print a comparison of two deliveries

## Usage

``` r
# S3 method for class 'dg_comparison'
print(x, ...)
```

## Arguments

- x:

  A \`dg_comparison\` from \[dg_compare()\].

- ...:

  Unused.

## Value

\`x\`, invisibly.

## Examples

``` r
new <- airquality
new$Ozone[1:40] <- NA
print(dg_compare(airquality, new))
#> 
#> ── Data quality comparison ─────────────────────────────────────────────────────
#> Rows: 153 -> 153
#> 
#> ── ISO/IEC 25012 characteristics ──
#> 
#> • accuracy: n/a -> n/a (not applicable)
#> • completeness: 0.839 -> 0.739 (declined)
#> • consistency: 1.000 -> 1.000 (unchanged)
#> • credibility: n/a -> n/a (not applicable)
#> • currentness: n/a -> n/a (not applicable)
#> 
#> Overall: 0.919 -> 0.869 (declined)
#> 
#> ── Measures that changed ──
#> 
#> • `COMP_REG` Record completeness: 0.725 -> 0.556 (declined)
#> • `COMP_VAL_ESP` Data value completeness: 0.952 -> 0.922 (declined)
#> 
#> ── What changed in the data ──
#> 
#> • More missing values in: Ozone (24.2% -> 42.5%)
```
