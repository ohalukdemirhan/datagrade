# One test per defect found in the dissertation's reference implementation.
# Each name states the defect, so a future regression reports what broke rather
# than which line number failed.

test_that("redundancy never reports the literal strings 'row' and 'col'", {
  # which(arr.ind = TRUE) returns a matrix whose *columns* are named "row" and
  # "col". Taking colnames() of it leaked those two strings into the result as
  # if they were data columns -- including on inputs with no redundancy at all.
  res <- flag_redundant_columns(iris, 0.5)
  expect_false(any(c("row", "col") %in% res$columns))
  expect_false(any(c("row", "col") %in% res$pairs$column_1))
  expect_true(all(res$columns %in% names(iris)))

  no_redundancy <- flag_redundant_columns(iris, 0.99)
  expect_length(no_redundancy$columns, 0L)
  expect_identical(nrow(no_redundancy$pairs), 0L)
})

test_that("a single redundant pair does not collapse the index matrix", {
  set.seed(1)
  df <- data.frame(a = rnorm(100), b = rnorm(100))
  df$c <- df$a * 2 + rnorm(100, sd = 0.01)
  res <- flag_redundant_columns(df, 0.95)
  expect_identical(nrow(res$pairs), 1L)
  expect_setequal(c(res$pairs$column_1, res$pairs$column_2), c("a", "c"))
  expect_length(res$columns, 1L)
})

test_that("consistency is a ratio in [0, 1] like every other dimension", {
  # The dissertation computed this proportion and then multiplied it by 10 as
  # though it were already a 0-10 score, which is why it reports 2.5% for iris
  # where 25% was meant.
  res <- calculate_consistency_score(iris, vif_threshold = 5)
  expect_gte(res$score, 0)
  expect_lte(res$score, 1)
  expect_identical(as_pct(res$score), round(res$score * 100, 1))

  report <- dg_assess(iris, verbose = FALSE)
  expect_true(all(report$scores[!is.na(report$scores)] <= 1))
  expect_true(all(report$scores[!is.na(report$scores)] >= 0))
})

test_that("a zero-variance column does not turn the outlier count into NA", {
  df <- data.frame(constant = rep(5, 50), varying = c(rnorm(49), 100))
  res <- detect_outliers(df)
  expect_false(is.na(res$total))
  by_col <- res$by_column
  expect_identical(by_col$n_outliers[by_col$column == "constant"], 0L)

  report <- dg_assess(df, verbose = FALSE)
  expect_false(is.na(report$plausibility))
})

test_that("identifier columns are detected before storage type is consulted", {
  # Appendix A.3 tested uniqueness last, so the "ID" branch was unreachable:
  # a character key matched is.character() and returned "Text" first.
  df <- data.frame(id = sprintf("CUST%03d", 1:20), n = rep(1:10, 2),
                   grp = rep(letters[1:4], 5), stringsAsFactors = FALSE)
  types <- detect_data_types(df)
  expect_identical(unname(types[["id"]]), "ID")
  expect_identical(unname(types[["grp"]]), "Categorical")
  expect_identical(check_unique_identifiers(df), "id")
})

test_that("a continuous numeric column is never mistaken for an identifier", {
  # Distinctness alone cannot identify a key: rnorm() is distinct in every row,
  # so a bare uniqueness test silently removed real measurement columns from
  # the analysis and inflated the consistency score to a perfect 1.
  set.seed(5)
  df <- data.frame(a = rnorm(500), b = rnorm(500), row_id = 1:500)
  df$d <- df$b * 1.0001
  types <- detect_data_types(df)
  expect_identical(unname(types[["a"]]), "Numeric")
  expect_identical(unname(types[["b"]]), "Numeric")
  expect_identical(unname(types[["d"]]), "Numeric")
  expect_identical(unname(types[["row_id"]]), "ID")

  report <- dg_assess(df, verbose = FALSE)
  expect_identical(report$identifiers, "row_id")
  expect_true(any(is.infinite(report$consistency$vif)))
  expect_lt(report$scores[["consistency"]], 1)
})

test_that("a mostly empty column is not mistaken for an identifier", {
  df <- data.frame(sparse = c("a", "b", rep(NA, 18)), n = 1:20,
                   stringsAsFactors = FALSE)
  expect_false(unname(detect_data_types(df)[["sparse"]]) == "ID")
})

test_that("text normalisation preserves non-ASCII letters, dates and e-mail", {
  # gsub("[^a-zA-Z0-9 ]", "") deleted every accent, every date separator and
  # every "@", silently corrupting the data it was supposed to assess.
  df <- data.frame(
    city = c("  Ağrı ", "Çorum"),
    email = c("a@b.com", "c@d.org"),
    when = c("2024-01-15", "2024-02-20"),
    stringsAsFactors = FALSE)

  gentle <- clean_text_columns(df)
  expect_identical(gentle$city, c("Ağrı", "Çorum"))
  expect_identical(gentle$email, df$email)
  expect_identical(gentle$when, df$when)

  # Even with punctuation stripping on, Unicode letters survive.
  strict <- clean_text_columns(df, strip_punctuation = TRUE)
  expect_identical(strict$city, c("Ağrı", "Çorum"))
  expect_identical(strict$email, c("abcom", "cdorg"))
})

test_that("dates are parsed before text cleaning so timeliness is measurable", {
  df <- data.frame(when = c("2024-01-15", "2024-02-20", "2024-03-25"),
                   value = 1:3, stringsAsFactors = FALSE)
  report <- dg_assess(df, verbose = FALSE, strip_punctuation = TRUE)
  expect_identical(report$parsed_dates, "when")
  expect_identical(nrow(report$dates), 1L)
  expect_false(is.na(report$scores[["currentness"]]))
  expect_identical(report$timeliness, report$scores[["currentness"]])
})

test_that("kurtosis is excess kurtosis, so a normal sample scores near zero", {
  # The dissertation's Figure 7 subtracts 3; moments::kurtosis() does not, so
  # the published formula and the published code disagreed by exactly 3.
  set.seed(42)
  df <- data.frame(x = rnorm(20000))
  res <- analyze_distribution(df)
  expect_lt(abs(res$excess_kurtosis), 0.25)
  expect_lt(abs(res$skewness), 0.1)
})

test_that("every figure is a real ggplot object, not a discarded theme", {
  # `ggplot(...) + theme_minimal() %>% print()` parses as
  # `ggplot(...) + (theme_minimal() %>% print())` because %>% binds tighter
  # than +. The theme was printed and the plot silently dropped, so none of
  # the figures in the dissertation could be produced by the code that ships
  # with it.
  report <- dg_assess(iris, verbose = FALSE)
  figures <- dg_plots(report)
  expect_gte(length(figures), 4L)
  for (nm in names(figures)) {
    expect_s3_class(figures[[nm]], "ggplot")
    expect_false(inherits(figures[[nm]], "theme"))
  }
})

test_that("assessment writes nothing to the global environment", {
  # The original called assign("imported_data", data, envir = .GlobalEnv),
  # which clobbers the user's workspace and fails R CMD check outright.
  before <- ls(envir = globalenv())
  dg_assess(iris, verbose = FALSE)
  expect_setequal(ls(envir = globalenv()), before)
})

test_that("the caller's data frame is never modified", {
  df <- data.frame(x = c(1, NA, 3), label = c(" A ", "b", "C"),
                   stringsAsFactors = FALSE)
  snapshot <- df
  dg_assess(df, verbose = FALSE)
  expect_identical(df, snapshot)
})

test_that("a date in another format is inconsistent, not missing", {
  # Parsing used to turn the minority-format values into NA, so a present
  # value was reported as missing and format consistency never saw it.
  d <- data.frame(id = 1:40,
                  when = format(as.Date("2026-01-01") + 0:39),
                  stringsAsFactors = FALSE)
  d$when[1:3] <- c("03/02/2026", "14 Feb 2026", "2026.02.15")
  r <- dg_assess(d, verbose = FALSE)
  m <- r$measures
  expect_identical(m$value[m$code == "COMP_VAL_ESP"], 1)
  expect_identical(m$value[m$code == "COMP_REG"], 1)
  expect_identical(m$a[m$code == "CONS_FORM"], 37)
  expect_identical(m$b[m$code == "CONS_FORM"], 40)
  cols <- r$missing$columns
  expect_identical(cols$n_missing[cols$column == "when"], 0L)
  expect_identical(r$unparsed_dates$column, "when")
  expect_identical(r$unparsed_dates$n, 3L)
  out <- cli::cli_fmt(print(r))
  expect_true(any(grepl("Dates in another format", out, fixed = TRUE)))
  # Genuinely missing dates are still missing.
  d$when[10] <- NA
  m2 <- dg_assess(d, verbose = FALSE)$measures
  expect_identical(m2$a[m2$code == "COMP_VAL_ESP"], 79)
})

test_that("blank cells neither block date detection nor count as errors", {
  # Seen on NYC 311 data: an open case has an empty closed_date, so a third of
  # the column was "" and the column was not recognised as dates at all.
  d <- data.frame(id = 1:30,
                  closed = c(format(as.Date("2026-11-01") + 0:19), rep("", 10)),
                  stringsAsFactors = FALSE)
  r <- dg_assess(d, verbose = FALSE)
  expect_true("closed" %in% r$parsed_dates)
  expect_identical(nrow(r$unparsed_dates), 0L)
  m <- r$measures
  expect_identical(m$a[m$code == "COMP_VAL_ESP"], 50)
  cols <- r$missing$columns
  expect_identical(cols$n_missing[cols$column == "closed"], 10L)
})

test_that("day-first dates are not read as year-first", {
  # as.Date("15/01/2024", "%Y/%m/%d") is 0015-01-20: strptime takes "15" as a
  # year and ignores the trailing "24". The year-first formats were tried
  # first, so every day-first column was parsed into the first century and
  # all of its records counted as stale.
  days <- as.Date("2026-11-01") + 0:19
  for (fmt in c("%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y")) {
    d <- data.frame(id = 1:20, when = format(days, fmt),
                    stringsAsFactors = FALSE)
    r <- dg_assess(d, verbose = FALSE)
    expect_identical(r$dates$min, min(days), label = fmt)
    expect_identical(nrow(r$unparsed_dates), 0L)
  }
  # A two-digit year is not a date in any of the supported formats.
  d <- data.frame(when = format(days, "%y-%m-%d"), stringsAsFactors = FALSE)
  expect_identical(dg_assess(d, verbose = FALSE)$parsed_dates, character(0))
})

test_that("a date column distinct in every row is a date, not a key", {
  d <- data.frame(day = as.Date("2026-01-01") + 0:29, x = rnorm(30))
  expect_identical(detect_data_types(d)[["day"]], "Date")
  expect_identical(dg_assess(d, verbose = FALSE)$identifiers, character(0))
})
