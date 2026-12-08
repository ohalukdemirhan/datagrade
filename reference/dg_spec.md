# Declare what the data is supposed to look like

Nine of the fifteen ISO/IEC 25012 quality properties cannot be computed
from a table alone, because their denominator counts \*the data items
for which an expectation is defined\* — and an expectation is something
a person declares, not something a data set contains. \`dg_spec()\` is
where those declarations go. Pass the result to \[dg_assess()\] as
\`spec\`.

## Usage

``` r
dg_spec(
  required = NULL,
  expected_records = NULL,
  null_equivalents = NULL,
  patterns = NULL,
  domains = NULL,
  ranges = NULL,
  reference = NULL,
  reference_key = NULL,
  foreign_keys = NULL,
  rules = NULL,
  formats = NULL,
  credible_ranges = NULL,
  credible_domains = NULL,
  source_trust = NULL,
  trusted_sources = NULL,
  update_column = NULL,
  update_interval = NULL,
  max_age = 3652.5,
  as_of = Sys.Date()
)
```

## Arguments

- required:

  Character vector of columns that must be populated. Drives record
  completeness (\`COMP_REG\`) and data value completeness
  (\`COMP_VAL_ESP\`). Defaults to every column when absent.

- expected_records:

  Expected number of records in a complete file. Drives file
  completeness (\`COMP_FICH\`).

- null_equivalents:

  Character vector of strings that are structurally present but
  semantically empty. Drives false completeness (\`FAL_COMP_FICH\`). A
  conservative default list is used when absent; pass \`character(0)\`
  to disable the check.

- patterns:

  Named list of regular expressions, one per column. A value is
  syntactically accurate when it matches. Drives \`EXAC_SINT\`.

- domains:

  Named list of permitted value sets, one per column. Also drives
  \`EXAC_SINT\`; a column may have a pattern, a domain, or both.

- ranges:

  Named list of \`c(min, max)\` numeric intervals, one per column.
  Drives accuracy range (\`RAN_EXAC\`). This is the \*declared\*
  interval ISO requires, as distinct from the interval \[dg_assess()\]
  derives from the data for its non-ISO \`plausibility\` measure.

- reference:

  A data frame holding known-correct values, and \`reference_key\` the
  column(s) joining it to the assessed data. Drives semantic accuracy
  (\`EXAC_SEMAN\`).

- reference_key:

  Character vector of join columns for \`reference\`.

- foreign_keys:

  Named list mapping a column in the data to the permitted value set it
  must draw from — either a vector of values, or a \`list(data = \<data
  frame\>, column = \<name\>)\` pair. Drives referential integrity
  (\`INT_REF\`).

- rules:

  Named list of one-sided formulas evaluated per record in the data,
  each of which must be \`TRUE\` for a record to be semantically
  consistent, e.g. \`list(order = ~ start_date \<= end_date)\`. Drives
  \`CONS_SEMAN\`.

- formats:

  Named list of regular expressions describing the required format of a
  column. Drives format consistency (\`CONS_FORM\`). Absent columns fall
  back to the dominant observed format, which is what makes
  \`CONS_FORM\` computable with no spec at all.

- credible_ranges:

  Named list of \`c(min, max)\` intervals outside which a value is not
  believable even if it is inside the valid range. Drives data values
  credibility (\`CRED_VAL_DAT\`).

- credible_domains:

  Named list of believable value sets per column. Also drives
  \`CRED_VAL_DAT\`.

- source_trust:

  Named list, or named character vector, giving the provenance of each
  column, together with \`trusted_sources\` naming the ones considered
  credible. Drives source credibility (\`CRED_FUEN\`).

- trusted_sources:

  Character vector of source names deemed credible.

- update_column:

  Name of the column carrying the update timestamp used by the
  currentness measures.

- update_interval:

  Longest acceptable gap between consecutive updates, as a \`difftime\`
  or a number of days. Drives update frequency (\`FREC_ACT\`).

- max_age:

  Longest acceptable age of a record, as a \`difftime\` or a number of
  days. Drives timeliness of update (\`CONV_ACT\`). Defaults to ten
  years, which is what makes \`CONV_ACT\` computable with no spec.

- as_of:

  Date the assessment is made relative to. Defaults to today.

## Value

An object of class \`dg_spec\`.

## Details

Every argument is optional. Each one you supply switches on the measures
that depend on it; each one you leave out leaves those measures reported
as \*not applicable\* rather than guessed at. Supplying nothing is legal
and gives the same six zero-configuration measures \[dg_assess()\]
computes on its own.

## Examples

``` r
spec <- dg_spec(
  required = c("Sepal.Length", "Species"),
  ranges   = list(Sepal.Length = c(4, 8)),
  domains  = list(Species = c("setosa", "versicolor", "virginica"))
)
spec
#> 
#> ── Data quality specification ──
#> 
#> • required columns: "Sepal.Length" and "Species"
#> • domains: "Species"
#> • ranges: "Sepal.Length"
#> 
#> ℹ Maximum record age 3652.5 days, assessed as of "2026-12-08".
dg_assess(iris, spec = spec, verbose = FALSE)$scores
#>     accuracy completeness  consistency  credibility  currentness 
#>        1.000        1.000        0.625           NA           NA 
```
