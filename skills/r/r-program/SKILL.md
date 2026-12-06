---
name: r-program
description: >
  Default conventions for writing, structuring, and maintaining R code and
  analysis scripts: project layout, script structure, coding style, testing
  basics, statistical reporting, package selection, and reproducibility. Use
  for any R programming task (new scripts, functions, refactoring,
  debugging, analysis pipelines) that a more specific r-* skill does not
  cover.
---

# r-program

## Purpose

General-purpose conventions for writing, structuring, and maintaining R
code and analysis scripts: project layout, script structure, coding
style, testing basics, statistical reporting, package selection, and
reproducibility. This is the default skill for any R programming task
that isn't covered by a more specific skill (package scaffolding, Shiny
structure, roxygen2 documentation, dependency management, defensive
programming, logging, or data storage).

## Source

tidyverse style guide: https://github.com/tidyverse/style  
R for Data Science: https://r4ds.hadley.nz/  
ggplot2: Elegant Graphics for Data Analysis: https://github.com/hadley/ggplot2-book/

## When to use this skill

- Writing a new R script, function, or analysis pipeline
- Refactoring existing R code
- Deciding how to lay out an R project or package
- Debugging code and needing a style/structure baseline
- Writing basic tests or statistical summaries
- Any general R question not covered by a more specialized skill below

Read the more specialized skill instead when the task is primarily about:

| Task | Skill |
|---|---|
| Creating or converting a package | `r-scaffold-pkg` |
| Shiny modules, `launch_app()`, `app.R` | `r-structure-shiny` |
| roxygen2 documentation details | `r-document-pkg` |
| DESCRIPTION/NAMESPACE dependencies | `r-manage-deps` |
| Storing datasets (`data/` vs `inst/extdata/`) | `r-manage-data` |
| Static files, `inst/www/`, `addResourcePath()` | `r-manage-resources` |
| `tryCatch()`, input validation, error handling | `r-defensive-prog` |
| Structured logging | `r-logging` |
| Desktop installer from a Shiny app-package | `r-shinyelectron-pkg` |

## Step-by-step workflow

### 1. Keep each pipeline step simple

Pipes are fine; complexity within a single step is not. Each step should
do one thing. Break multi-variable transformations into separate, named
steps and add verification output (`cat()`, `glimpse()`, `summary()`)
after filters, merges, or any transform that could introduce `NA`/`Inf`.

```r
# good: one operation per step
result <- data |>
  filter(x > 0) |>
  mutate(y = log(x)) |>
  group_by(group) |>
  summarise(mean_y = mean(y), .groups = "drop")
```

```r
# bad: many transformations crammed into one mutate()
result <- data |>
  mutate(
    x_clean = ifelse(x < 0, NA, x),
    x_log = log(x_clean + 1),
    x_scaled = (x_log - mean(x_log, na.rm = TRUE)) / sd(x_log, na.rm = TRUE),
    outcome = x_scaled * as.numeric(factor(z))
  )
```

Instead, split into labeled stages (clean → scale → combine), each with
its own `mutate()` and a comment describing the stage.

### 2. Structure projects as packages

All R projects should be structured as an R package, even analysis-only
projects:

```
project/
├── R/              # function definitions (with roxygen2)
├── data-raw/       # scripts to create/download data
├── data/           # .rda data goes here
├── man/            # help files (generated from roxygen2)
├── vignettes/      # documentation (R Markdown/Quarto)
├── inst/extdata/   # non-R data files (.csv, .xlsx, etc.)
├── inst/scripts/   # non-R scripts (.sh, .py)
└── tests/          # testthat tests
```

Use `here::here()` for all paths (never `setwd()`). Scripts should be
self-contained and runnable from the project root.

### 3. Structure standalone scripts consistently

For analysis scripts that aren't part of a package, use `# section ----`
comments and this ordering:

```r
# load packages ----
library(tidyverse)
library(here)

set.seed(12345)

# load data ----
data <- read_csv(here("data", "raw", "datafile.csv"))

# inspect ----
glimpse(data)
summary(data)

# analysis (step-by-step with verification) ----
# ...

# session info ----
cat("\n=== Session Info ===\n")
sessionInfo()
```

### 4. Document functions with roxygen2 (basics)

Every exported function needs `@param`, `@return`, and at least one
runnable `@examples`. For markdown formatting, `@section`,
`@inheritParams`, and NAMESPACE mechanics, read `r-document-pkg`.

```r
#' Calculate group means with robust SEs
#'
#' @param data A data frame containing the variables
#' @param outcome Character. Name of the outcome variable
#' @param group Character. Name of the grouping variable
#'
#' @return A tibble with group means and standard errors
#'
#' @examples
#' calc_group_means(mtcars, "mpg", "cyl")
calc_group_means <- function(data, outcome, group) {
  # ...
}
```

### 5. Write tests for non-trivial functions

Use `testthat` for any function longer than ~5 lines. Cover edge cases:
empty inputs, `NA` values, single-row data.

```r
test_that("function handles empty data gracefully", {
  expect_error(my_function(data.frame()), "Data must have")
})

test_that("function handles NA values", {
  result <- my_function(data_with_nas)
  expect_false(any(is.na(result$estimate)))
})
```

### 6. Validate inputs and fail fast

Validate at the start of a function; error messages should state what
was expected and what was received. Use `tryCatch()` around external
operations (file I/O, API calls). For richer patterns
(`withCallingHandlers()`, Shiny `validate()`/`need()`, pairing with
logging), read `r-defensive-prog`.

```r
my_function <- function(data, var) {
  stopifnot(
    "data must be a data frame" = is.data.frame(data),
    "data cannot be empty" = nrow(data) > 0,
    "var must be in data" = var %in% names(data)
  )

  result <- tryCatch(
    read_csv(here("data", "file.csv")),
    error = function(e) stop("Failed to read data file: ", e$message)
  )
}
```

### 7. Report statistical results carefully

- Check model assumptions before running parametric tests
- Use `broom::tidy()` for clean, tidy model output
- Use `estimatr::lm_robust()` when robust standard errors are warranted
- Report confidence intervals alongside point estimates
- Use `modelsummary` for publication-ready tables

### 8. Choose packages deliberately

- **Essential**: `tidyverse`, `here`, `broom`, `modelsummary`
- **Visualization**: `viridis` (required for colorblind-safe palettes),
  `patchwork`, `ggeffects`
- Minimize dependencies — prefer base R or tidyverse over niche packages
- Note installation for any new package suggested:
  `# install.packages("pkg")`
- Don't call `library()` inside functions — use `::` notation

### 9. End every script with session info

```r
cat("\n=== Session Info ===\n")
sessionInfo()
```

For manuscripts or other critical, long-lived analyses, also lock
package versions:

```r
renv::snapshot()
```

## Critical rules

- **No complex nested logic in a single pipe step.** Break into
  separate, named steps.
- **No default color palettes.** Always use viridis (`scale_*_viridis_*`)
  or `scale_*_brewer(palette = "Set2")` for colorblind accessibility.
  Never use rainbow palettes or red/green combinations.
- **No `=` for assignment.** Use `<-`.
- **No `T`/`F`.** Use `TRUE`/`FALSE`.
- **No `attach()`.** Use explicit `::` or top-level `library()`.
- **No hardcoded file paths.** Use `here::here()`.
- **No `1:length(x)`.** Use `seq_along(x)`.
- **No `sapply()`.** Use `vapply()` or `map_*()` for type safety.
- **No `subset()` in functions.** Use `filter()`.
- **No `print()` statements left in production functions.**
- **Always `set.seed()`** before any random process.
- **Every script ends with `sessionInfo()`.**
- **Comments are lowercase**, not sentence case.
- When modifying someone else's code: preserve their variable naming,
  don't refactor unrelated code unless asked, mention (but don't
  silently fix) unrelated bugs, and match existing indentation/spacing.

## Common follow-up skills

- `r-scaffold-pkg` — once a project outgrows a single script
- `r-document-pkg` — for full roxygen2 conventions (markdown,
  `@section`, `@inheritParams`, NAMESPACE)
- `r-defensive-prog` — for deeper error-handling and validation
  patterns
- `r-manage-deps` — once functions depend on non-base packages
- `r-manage-data` — for deciding between `data/` and `inst/extdata/`
- `r-manage-resources` — for static files (images, CSS) shipped with
  a package
- `shell-style` — for `.sh` scripts in `inst/scripts/` (Google Shell
  Style Guide)
