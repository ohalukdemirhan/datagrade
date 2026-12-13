# Writes the conformance cases the Python port is checked against.
#
# Each case is a CSV file plus an optional spec in JSON. R reads the CSV with
# dg_assess(path = ...), exactly as a user would, and the results are written
# to expected.json. Run from this directory after any change to the R package:
#
#   Rscript generate.R
#
# The Python tests read the same files and must reproduce every count.
suppressPackageStartupMessages(library(datagrade))
set.seed(42)
dir.create("data", showWarnings = FALSE)

write <- function(df, name) {
  utils::write.csv(df, file.path("data", paste0(name, ".csv")),
                   row.names = FALSE, na = "NA")
}

# Built-in data sets.
write(iris, "iris")
write(airquality, "airquality")
write(cbind(model = rownames(mtcars), mtcars), "mtcars")
write(ToothGrowth, "toothgrowth")
write(warpbreaks, "warpbreaks")
write(esoph[, c("agegp", "alcgp", "ncases", "ncontrols")], "esoph")

# A messy operational extract: identifiers, text, blanks, null-equivalents,
# dates in a second format, future and ancient dates, duplicates, a collinear
# column and outliers.
n <- 300
orders <- data.frame(
  order_id = sprintf("ORD-%05d", seq_len(n)),
  customer = sample(c("Acme Ltd", "Globex", "Initech", "Umbrella", "N/A", ""),
                    n, replace = TRUE, prob = c(.3, .25, .2, .15, .05, .05)),
  country = sample(c("GB", "TR", "DE", "FR", "unknown"), n, replace = TRUE),
  placed = format(as.Date("2025-01-01") + sample(0:600, n, replace = TRUE)),
  shipped = format(as.Date("2025-01-03") + sample(0:600, n, replace = TRUE)),
  quantity = sample(1:20, n, replace = TRUE),
  unit_price = round(rlnorm(n, 3, 0.6), 2),
  stringsAsFactors = FALSE)
orders$total <- round(orders$quantity * orders$unit_price, 2)
orders$discount <- round(orders$total * 0.1 + rnorm(n, 0, 0.5), 2)
orders$unit_price[c(5, 77, 150)] <- c(9999, 0.01, 4200)
orders$quantity[sample(n, 25)] <- NA
orders$shipped[sample(n, 30)] <- ""
orders$placed[c(10, 20, 30)] <- c("12/03/2025", "2025.07.01", "soon")
orders$placed[40] <- "2099-01-01"
orders$placed[41] <- "1950-06-30"
orders$postcode <- sprintf("%s%d %d%s", sample(LETTERS, n, TRUE),
                           sample(1:99, n, TRUE), sample(1:9, n, TRUE),
                           paste0(sample(LETTERS, n, TRUE),
                                  sample(LETTERS, n, TRUE)))
orders$postcode[sample(n, 12)] <- tolower(sample(LETTERS, 12, TRUE))
orders <- rbind(orders, orders[c(3, 8, 13), ])
orders$order_id[n + 1:3] <- orders$order_id[c(3, 8, 13)]
write(orders, "orders")

# Day-first dates, which the year-first formats once claimed as year 15.
visits <- data.frame(
  visit = format(as.Date("2024-02-01") + 0:99, "%d/%m/%Y"),
  site = rep(c("north", "south"), 50),
  score = round(rnorm(100, 50, 10), 1),
  stringsAsFactors = FALSE)
write(visits, "visits_dayfirst")
visits$visit <- format(as.Date("2024-02-01") + 0:99, "%d.%m.%Y")
write(visits, "visits_dotted")

# Logical columns, an all-NA column, a constant column, perfect collinearity.
flags <- data.frame(
  id = 1:60,
  active = sample(c(TRUE, FALSE, NA), 60, replace = TRUE),
  empty = NA,
  constant = 7,
  x = rnorm(60))
flags$y <- 2 * flags$x + 1
flags$z <- flags$x + flags$y
flags$w <- rnorm(60)
write(flags, "flags")

# Free text, which has no format to conform to.
notes <- data.frame(
  note = vapply(seq_len(80), function(i) paste(sample(c(
    "late", "delivery", "box", "damaged", "customer", "called", "refund",
    "ok", "again", "2", "items"), sample(3:9, 1), TRUE), collapse = " "),
    character(1)),
  grade = sample(c("A", "B", "C"), 80, TRUE),
  stringsAsFactors = FALSE)
write(notes, "notes")

specs <- list(
  iris = list(
    required = c("Sepal.Length", "Species"),
    ranges = list(Sepal.Length = c(4.5, 7.5), Petal.Width = c(0, 2)),
    domains = list(Species = c("setosa", "versicolor")),
    credible_ranges = list(Sepal.Width = c(2.5, 4)),
    expected_records = 160),
  orders = list(
    patterns = list(order_id = "^ORD-[0-9]{5}$",
                    postcode = "^[A-Z]{1,2}[0-9]{1,2} [0-9][A-Z]{2}$"),
    domains = list(country = c("GB", "TR", "DE", "FR")),
    ranges = list(unit_price = c(0.5, 500), quantity = c(1, 20)),
    foreign_keys = list(customer = c("Acme Ltd", "Globex", "Initech")),
    rules = list(order = "placed <= shipped", positive = "total > 0"),
    formats = list(country = "^[A-Z]{2}$"),
    credible_domains = list(country = c("GB", "TR")),
    source_trust = list(order_id = "erp", customer = "crm", total = "erp"),
    trusted_sources = c("erp"),
    update_column = "placed",
    update_interval = 3,
    max_age = 365,
    as_of = "2026-06-30"),
  airquality = list(
    required = c("Ozone", "Temp", "Month", "Day"),
    ranges = list(Temp = c(60, 95)),
    expected_records = 153,
    rules = list(summer = "Month >= 5")),
  visits_dayfirst = list(as_of = "2024-06-01", max_age = 60,
                         update_interval = 1),
  visits_dotted = list(as_of = "2024-06-01", max_age = 60),
  flags = list(null_equivalents = character(0))
)

to_spec <- function(s) {
  if (is.null(s)) return(dg_spec(as_of = as.Date("2026-06-30")))
  if (!is.null(s$rules)) {
    s$rules <- lapply(s$rules, function(r) stats::as.formula(paste("~", r)))
  }
  s$as_of <- as.Date(s$as_of %||% "2026-06-30")
  do.call(dg_spec, s)
}
`%||%` <- function(x, y) if (is.null(x)) y else x

cases <- sub("[.]csv$", "", list.files("data", pattern = "[.]csv$"))
settings <- list(
  default = list(),
  iqr_median = list(outlier_method = "iqr", imputation_method = "median",
                    correlation_threshold = 0.7, vif_threshold = 10))

num <- function(x) {
  x <- unname(x)
  x[is.infinite(x)] <- 1e308 * sign(x[is.infinite(x)])
  x
}

out <- list()
for (case in cases) {
  for (set_name in names(settings)) {
    spec <- to_spec(specs[[case]])
    r <- do.call(dg_assess, c(list(path = file.path("data", paste0(case, ".csv")),
                                   spec = spec, verbose = FALSE),
                              settings[[set_name]]))
    out[[paste(case, set_name, sep = "/")]] <- list(
      case = case, settings = set_name,
      n_row = r$n_row, n_col = r$n_col,
      types = as.list(r$types),
      parsed_dates = r$parsed_dates,
      unparsed = setNames(as.list(r$unparsed_dates$n), r$unparsed_dates$column),
      measures = lapply(seq_len(nrow(r$measures)), function(i) list(
        code = r$measures$code[i], value = r$measures$value[i],
        a = r$measures$a[i], b = r$measures$b[i],
        applicable = r$measures$applicable[i])),
      scores = as.list(r$scores),
      overall = r$overall,
      plausibility = r$plausibility,
      missing = setNames(as.list(r$missing$columns$n_missing),
                         r$missing$columns$column),
      n_complete_rows = r$missing$n_complete_rows,
      duplicates = r$duplicates$n,
      outliers = setNames(as.list(r$outliers$by_column$n_outliers),
                          r$outliers$by_column$column),
      redundant_pairs = nrow(r$redundancy$pairs),
      redundant_drop = r$redundancy$columns,
      vif = as.list(num(r$consistency$vif)) |>
        stats::setNames(names(r$consistency$vif)),
      inflated = r$consistency$inflated,
      distribution = lapply(seq_len(nrow(r$distribution)), function(i) list(
        column = r$distribution$column[i],
        skewness = r$distribution$skewness[i],
        excess_kurtosis = r$distribution$excess_kurtosis[i],
        shapiro_p = r$distribution$shapiro_p[i])),
      dates = lapply(seq_len(nrow(r$dates)), function(i) list(
        column = r$dates$column[i], min = format(r$dates$min[i]),
        max = format(r$dates$max[i]), n_future = r$dates$n_future[i])))
  }
}
jsonlite::write_json(list(
  generated_with = paste("datagrade", packageVersion("datagrade")),
  specs = specs, settings = settings, cases = out),
  "expected.json", auto_unbox = TRUE, digits = NA, null = "null",
  na = "null", pretty = TRUE)
cat("wrote", length(out), "cases\n")
