# Identify columns that could serve as a unique key

Identify columns that could serve as a unique key

## Usage

``` r
check_unique_identifiers(data)
```

## Arguments

- data:

  A data frame.

## Value

A character vector of candidate key columns, possibly empty.

## Examples

``` r
orders <- data.frame(order_id = sprintf("A%03d", 1:50),
                     amount = round(runif(50, 5, 100), 2))
check_unique_identifiers(orders)
#> [1] "order_id"
```
