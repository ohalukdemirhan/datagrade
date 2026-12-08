# A recessive ggplot2 theme for quality-report figures

Grid and axes are deliberately low-contrast so the marks carry the
reading.

## Usage

``` r
theme_dg(base_size = 12)
```

## Arguments

- base_size:

  Base font size in points.

## Value

A \[ggplot2::theme()\] object.

## Examples

``` r
library(ggplot2)
ggplot(mtcars, aes(wt, mpg)) +
  geom_point() +
  theme_dg()
```
