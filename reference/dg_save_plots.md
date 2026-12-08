# Save every report figure to a directory

Save every report figure to a directory

## Usage

``` r
dg_save_plots(x, dir, width = 9, height = 5.5, dpi = 150, device = "png")
```

## Arguments

- x:

  A \`dg_report\`.

- dir:

  Output directory, created if needed. There is no default, so nothing
  is written unless a path is given.

- width, height, dpi:

  Passed to \[ggplot2::ggsave()\].

- device:

  File format.

## Value

The file paths, invisibly.

## Examples

``` r
report <- dg_assess(iris, verbose = FALSE)
out <- file.path(tempdir(), "datagrade-figures")
paths <- dg_save_plots(report, out)
basename(paths)
#> [1] "scores.png"       "missing.png"      "correlation.png"  "outliers.png"    
#> [5] "distribution.png"
unlink(out, recursive = TRUE)
```
