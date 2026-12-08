# Assess the distribution of every numeric column

Reports skewness, excess kurtosis and a Shapiro-Wilk normality test. The
test is limited to 5,000 observations by its own definition, so larger
columns are tested on a deterministic subsample and the sample size used
is reported.

## Usage

``` r
analyze_distribution(data, sample_size = 5000L, seed = 1L)
```

## Arguments

- data:

  A data frame.

- sample_size:

  Observations used for the normality test.

- seed:

  Seed for the subsample, so repeated runs agree.

## Value

A data frame with one row per numeric column.

## Examples

``` r
analyze_distribution(iris)
#>         column   n   skewness excess_kurtosis    shapiro_p shapiro_n normal
#> 1 Sepal.Length 150  0.3086407      -0.6058125 1.018116e-02       150  FALSE
#> 2  Sepal.Width 150  0.3126147       0.1387047 1.011543e-01       150   TRUE
#> 3 Petal.Length 150 -0.2694109      -1.4168574 7.412263e-10       150  FALSE
#> 4  Petal.Width 150 -0.1009166      -1.3581792 1.680465e-08       150  FALSE
```
