# Compare two deliveries of the same data set

Assesses two versions of a data set — last month's extract and this
month's, the file before and after a pipeline change — and reports what
changed, property by property, on the ISO/IEC 25012 model.

## Usage

``` r
dg_compare(old, new, spec = NULL, tolerance = 0.01, ...)

# S3 method for class 'dg_comparison'
as.data.frame(x, row.names = NULL, optional = FALSE, ...)
```

## Arguments

- old, new:

  Two data frames, or two \`dg_report\` objects from \[dg_assess()\].
  \`old\` is the reference.

- spec:

  A \[dg_spec()\] applied to both versions. Ignored when reports are
  passed.

- tolerance:

  Smallest absolute change in a measure, characteristic or overall score
  that counts as a change. Defaults to one percentage point.

- ...:

  Further arguments passed to \[dg_assess()\] for both versions, such as
  \`outlier_method\` or \`check_duplicates\`. Ignored when reports are
  passed.

- x:

  A \`dg_comparison\`.

- row.names, optional:

  Unused; present for compatibility with the generic.

## Value

An object of class \`dg_comparison\`: a list with \`overall\`,
\`scores\` and \`measures\` (each with \`old\`, \`new\`, \`change\` and
\`status\` columns), \`schema\` (added, removed and retyped columns),
\`rows\`, \`duplicates\`, \`missing\` (per shared column) and the two
reports as \`old\` and \`new\`. \`as.data.frame()\` returns the measure
table.

## Details

Both versions are scored against the same \[dg_spec()\] and the same
settings, so a change in a score is a change in the data and not in the
yardstick. When two existing \`dg_report\` objects are passed instead,
they are compared as they are, and a warning is raised if they were
produced with different specifications or settings.

A measure is reported as \`declined\` or \`improved\` only when its
value moves by more than \`tolerance\`. A measure that is computable in
one version and not the other — a date column that disappeared, a
declared column that was dropped — is reported as \`lost\` or \`gained\`
rather than as a numeric change, because "not applicable" is not a score
of zero.

Alongside the scores the comparison reports the structural changes that
most often explain them: columns added or removed, columns whose
detected type changed, the row count, the duplicate rate and the
missing-value rate of every column the two versions share.

## Examples

``` r
old <- airquality
new <- airquality
new$Ozone[1:40] <- NA          # a sensor stopped reporting
new$Wind <- NULL               # a column was dropped upstream
cmp <- dg_compare(old, new)
cmp
#> 
#> ── Data quality comparison ─────────────────────────────────────────────────────
#> Rows: 153 -> 153
#> 
#> ── ISO/IEC 25012 characteristics ──
#> 
#> • accuracy: n/a -> n/a (not applicable)
#> • completeness: 0.839 -> 0.731 (declined)
#> • consistency: 1.000 -> 1.000 (unchanged)
#> • credibility: n/a -> n/a (not applicable)
#> • currentness: n/a -> n/a (not applicable)
#> 
#> Overall: 0.919 -> 0.865 (declined)
#> 
#> ── Measures that changed ──
#> 
#> • `COMP_REG` Record completeness: 0.725 -> 0.556 (declined)
#> • `COMP_VAL_ESP` Data value completeness: 0.952 -> 0.906 (declined)
#> 
#> ── What changed in the data ──
#> 
#> • Columns removed: Wind
#> • More missing values in: Ozone (24.2% -> 42.5%)
cmp$scores
#>   characteristic     old      new    change         status
#> 1       accuracy      NA       NA        NA not applicable
#> 2   completeness 0.83878 0.730719 -0.108061       declined
#> 3    consistency 1.00000 1.000000  0.000000      unchanged
#> 4    credibility      NA       NA        NA not applicable
#> 5    currentness      NA       NA        NA not applicable
cmp$missing[cmp$missing$status != "unchanged", ]
#>   column       old       new    change   status
#> 1  Ozone 0.2418301 0.4248366 0.1830065 declined

# With a declared expectation, the accuracy measures are compared too.
spec <- dg_spec(ranges = list(Temp = c(50, 100)))
hot <- airquality
hot$Temp[1:10] <- 120
dg_compare(airquality, hot, spec = spec)$measures[1:3, ]
#>         code           property characteristic old       new      change
#> 1  EXAC_SINT Syntactic accuracy       accuracy  NA        NA          NA
#> 2 EXAC_SEMAN  Semantic accuracy       accuracy  NA        NA          NA
#> 3   RAN_EXAC     Accuracy range       accuracy   1 0.9346405 -0.06535948
#>           status
#> 1 not applicable
#> 2 not applicable
#> 3       declined
```
