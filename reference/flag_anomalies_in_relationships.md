# Flag rows whose variable relationships look anomalous

Fits a random forest predicting the first numeric column from the others
and flags rows whose residual exceeds \`sd_threshold\` standard
deviations. The model is always fitted on a deterministic subsample,
then applied to the full data, so cost is bounded by \`sample_size\`
rather than by the input size.

## Usage

``` r
flag_anomalies_in_relationships(
  data,
  target = NULL,
  sample_size = 20000L,
  sd_threshold = 2,
  ntree = 100L,
  seed = 1L
)
```

## Arguments

- data:

  A data frame.

- target:

  Column to predict. Defaults to the first numeric column.

- sample_size:

  Rows used to fit the model.

- sd_threshold:

  Residual cut-off in standard deviations.

- ntree:

  Number of trees.

- seed:

  Seed for both the subsample and the forest.

## Value

A list with the number of anomalies, their share, and example rows; or
\`NULL\` when the input has too few numeric columns.

## Details

Requires the suggested randomForest package.

## Examples

``` r
# \donttest{
if (requireNamespace("randomForest", quietly = TRUE)) {
  flagged <- flag_anomalies_in_relationships(mtcars, target = "mpg",
                                             ntree = 50)
  flagged$n
}
#> [1] 1
# }
```
