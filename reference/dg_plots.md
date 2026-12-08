# Figures for a quality report

Returns a named list of ggplot2 objects. Every figure is built from
statistics precomputed during \[dg_assess()\] — bin counts, five-number
summaries, a correlation matrix — so the plot objects never carry the
raw observations and rendering cost does not grow with the number of
rows.

## Usage

``` r
dg_plots(x, which = NULL)

# S3 method for class 'dg_report'
plot(x, y, ...)
```

## Arguments

- x:

  A \`dg_report\`.

- which:

  Names of the figures to build. Defaults to all available.

- y:

  Unused.

- ...:

  Unused.

## Value

A named list of ggplot objects: \`scores\`, \`missing\`,
\`correlation\`, \`outliers\`, \`distribution\`.

## Examples

``` r
report <- dg_assess(airquality, verbose = FALSE)
figures <- dg_plots(report)
names(figures)
#> [1] "scores"       "missing"      "correlation"  "outliers"     "distribution"
```
