# Detect the semantic type of every column

Unlike a plain \`class()\` lookup this distinguishes an identifier
column from an ordinary numeric or text column, and a low-cardinality
text column from free text.

## Usage

``` r
detect_data_types(data, categorical_max = 20L)
```

## Arguments

- data:

  A data frame.

- categorical_max:

  Columns with at most this many distinct values are reported as
  \`"Categorical"\` rather than \`"Text"\`.

## Value

A named character vector, one entry per column, with values \`"ID"\`,
\`"Numeric"\`, \`"Text"\`, \`"Date"\`, \`"Categorical"\` or
\`"Logical"\`.

## Details

The uniqueness test is evaluated \*\*before\*\* the storage-type tests.
In the dissertation's pseudocode (Appendix A.3) it came last, which made
the \`"ID"\` branch unreachable: a character key matched
\`is.character()\` and returned \`"Text"\` first.

## Examples

``` r
detect_data_types(data.frame(id = c("a", "b"), n = 1:2))
#>   id    n 
#> "ID" "ID" 
```
