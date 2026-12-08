# Count duplicate rows

Returns a count and a small sample rather than the full set of
duplicated rows. On a data set with millions of near-identical rows,
materialising every duplicate can be larger than the input itself.

## Usage

``` r
detect_duplicates(data, columns = NULL, max_examples = 5L)
```

## Arguments

- data:

  A data frame.

- columns:

  Optional subset of columns defining a duplicate.

- max_examples:

  Number of example rows to retain.

## Value

A list with \`n\` (count), \`rate\` (share of rows) and \`examples\`.

## Examples

``` r
dupes <- rbind(mtcars, mtcars[1:3, ])
detect_duplicates(dupes)$n
#> [1] 3
detect_duplicates(mtcars, columns = c("cyl", "gear"))$rate
#> [1] 0.75
```
