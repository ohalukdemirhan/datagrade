# Normalise text columns without destroying information

Trims whitespace and collapses internal runs of spaces. Case folding and
punctuation stripping are opt-in and, when enabled, are Unicode-aware.

## Usage

``` r
clean_text_columns(data, lowercase = FALSE, strip_punctuation = FALSE)
```

## Arguments

- data:

  A data frame.

- lowercase:

  Fold to lower case.

- strip_punctuation:

  Remove characters that are neither alphanumeric nor whitespace.
  Unicode letters and digits are preserved.

## Value

The data frame with its character columns normalised.

## Details

The dissertation's implementation applied \`gsub("\[^a-zA-Z0-9 \]",
"")\` unconditionally, which deleted every accented and non-Latin
character, every date separator and every \`@\` in an e-mail address.
Assessment is a diagnosis, not a treatment, so nothing here is
destructive by default.

## Examples

``` r
clean_text_columns(data.frame(city = c("  Agri ", "Corum")))
#>    city
#> 1  Agri
#> 2 Corum
```
