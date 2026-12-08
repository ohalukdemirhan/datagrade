# Assess the quality of a data set

Runs every check in the package and returns a \`dg_report\` object
scoring the data on the five inherent characteristics of the ISO/IEC
25012 data quality model — accuracy, completeness, consistency,
credibility and currentness — through the fifteen quality properties
beneath them. Each property is measured as a ratio \`A / B\` over
counted data items, the form ISO/IEC 25024 measurement functions take.

## Usage

``` r
dg_assess(
  data = NULL,
  path = NULL,
  spec = NULL,
  outlier_method = c("z_score", "iqr"),
  imputation_method = c("mean", "median", "none"),
  correlation_threshold = 0.5,
  vif_threshold = 5,
  category_column = NULL,
  weights = c(accuracy = 1, completeness = 1, consistency = 1, credibility = 1,
    currentness = 1),
  clean_text = TRUE,
  strip_punctuation = FALSE,
  parse_dates = TRUE,
  check_duplicates = TRUE,
  anomaly_detection = FALSE,
  sample_size = 1e+05,
  seed = 1L,
  keep_data = FALSE,
  verbose = TRUE
)

data_quality_assessment(...)
```

## Arguments

- data:

  A data frame. Either \`data\` or \`path\` must be supplied.

- path:

  Path to a \`.csv\`, \`.xls\` or \`.xlsx\` file.

- spec:

  A \[dg_spec()\] declaring what the data is supposed to look like.
  Optional; without it the nine specification-dependent measures report
  as not applicable.

- outlier_method:

  \`"z_score"\` (default) or \`"iqr"\`.

- imputation_method:

  \`"mean"\` (default), \`"median"\` or \`"none"\`.

- correlation_threshold:

  Absolute correlation above which a column pair is reported as
  redundant.

- vif_threshold:

  Variance inflation factor above which a column counts against the
  consistency score.

- category_column:

  Optional grouping column for outlier and correlation analysis.

- weights:

  Named weights for the five characteristics in the overall score.
  Characteristics that do not apply to the data are dropped and the
  remaining weights renormalised. \`timeliness\` is accepted as an alias
  for \`currentness\`.

- clean_text:

  Normalise whitespace in character columns.

- strip_punctuation:

  Also remove punctuation. Unicode-aware; off by default because it is
  destructive.

- parse_dates:

  Convert character columns that parse cleanly as dates. Required for
  the timeliness dimension to be measurable from a CSV.

- check_duplicates:

  Whether to run the duplicate scan, the only check whose cost is
  superlinear in row count.

- anomaly_detection:

  Fit a random forest to flag anomalous rows.

- sample_size:

  Row budget for the checks that subsample.

- seed:

  Seed used by every subsampling step.

- keep_data:

  Retain the imputed data frame on the returned object.

- verbose:

  Print progress to the console.

- ...:

  Passed to \[dg_assess()\].

## Value

An object of class \`dg_report\`. See \[print.dg_report()\],
\[summary.dg_report()\] and \[dg_plots()\].

## Details

Six of the fifteen properties are computable from a table alone. The
other nine have a denominator that counts \*the items for which an
expectation is declared\*, which no data set contains; supply a
\[dg_spec()\] to make them measurable. Without one they are reported as
not applicable and dropped from the aggregate, never scored as zero.

A sixth, non-ISO score is reported alongside them. \`plausibility\` is
the outlier-based measure this package used before it followed the
standard: it compares values against an interval \*derived\* from the
data rather than one declared in a specification. That makes it useful
and cheap on data with no documentation, but it is not accuracy in the
ISO sense — an outlier need not be wrong, and a wrong value can sit
exactly on the mean — so it is reported separately and excluded from the
overall score.

The function never modifies the caller's data. Text normalisation and
imputation are applied to an internal copy used for the statistics, and
the imputed frame is returned only when \`keep_data = TRUE\`.

\`data_quality_assessment()\` is the name used in the dissertation and
is kept as an alias.

## Examples

``` r
report <- dg_assess(iris, verbose = FALSE)
report$scores
#>     accuracy completeness  consistency  credibility  currentness 
#>           NA        1.000        0.625           NA           NA 
report$measures[, c("code", "value", "a", "b")]
#>             code value   a   b
#> 5      EXAC_SINT    NA  NA  NA
#> 6     EXAC_SEMAN    NA  NA  NA
#> 7       RAN_EXAC    NA  NA  NA
#> 1       COMP_REG  1.00 150 150
#> 2   COMP_VAL_ESP  1.00 750 750
#> 3      COMP_FICH    NA  NA  NA
#> 4  FAL_COMP_FICH  1.00 150 150
#> 8        INT_REF    NA  NA  NA
#> 9      RIES_INCO  0.25   1   4
#> 10    CONS_SEMAN    NA  NA  NA
#> 11     CONS_FORM  1.00 150 150
#> 12  CRED_VAL_DAT    NA  NA  NA
#> 13     CRED_FUEN    NA  NA  NA
#> 14      FREC_ACT    NA  NA  NA
#> 15      CONV_ACT    NA  NA  NA

# Declaring an expectation makes the accuracy measures computable.
spec <- dg_spec(ranges = list(Sepal.Length = c(4, 8)),
                domains = list(Species = levels(iris$Species)))
dg_assess(iris, spec = spec, verbose = FALSE)$scores
#>     accuracy completeness  consistency  credibility  currentness 
#>        1.000        1.000        0.625           NA           NA 
```
