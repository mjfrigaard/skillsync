---
name: r-test-shiny
description: >
  Writes and reviews tests for a Shiny app built as an R package: testthat
  unit tests, module tests with testServer(), fixtures and helpers, smoke
  tests, and end-to-end shinytest2 tests. Use when adding, fixing, or
  reviewing tests for a Shiny app-package.
---

# r-test-shiny

## Purpose

Write and review tests for a Shiny application structured as an R package. Covers unit tests, module integration tests with `testServer()`, smoke tests, fixtures and helpers, and end-to-end tests with `shinytest2`.

## Source

R Packages, testing basics: https://r-pkgs.org/testing-basics.html  
Mastering Shiny, testing: https://mastering-shiny.org/scaling-testing.html  
testthat docs (https://testthat.r-lib.org), shinytest2 (https://rstudio.github.io/shinytest2/)

## When to use this skill

Writing or reviewing tests for an R Shiny app-package: unit tests for helpers, module tests with `testServer()`, fixtures, smoke tests, or browser-driven `shinytest2` tests.

---

## Test Suite Setup

Initialize the test infrastructure once per package:

```r
usethis::use_testthat(3)
```

This creates `tests/testthat/` and sets `Config/testthat/edition: 3` in `DESCRIPTION`. Add `testthat (>= 3.0.0)` to `Suggests` in `DESCRIPTION`.

Create a test file for each source file under `R/`:

```r
usethis::use_test("launch_app")   # → tests/testthat/test-launch_app.R
usethis::use_test("mod_scatter")  # → tests/testthat/test-mod_scatter.R
```

Run tests:

| Action | Shortcut | Function |
|---|---|---|
| Run all tests | Ctrl/Cmd+Shift+T | `devtools::test()` |
| Run active test file | Ctrl/Cmd+Shift+T (cursor in test) | `testthat::test_active_file()` |
| Coverage for active file | | `devtools::test_coverage_active_file()` |

## Test File Structure

Use `describe()` / `it()` (BDD style) to mirror specifications:

```r
describe("mod_var_input_server()", {
  it("returns a reactive list with selected variable names", {
    shiny::testServer(mod_var_input_server, {
      session$setInputs(var = "mpg", color = "red")
      session$flushReact()
      result <- session$returned()
      expect_equal(result$var, "mpg")
      expect_equal(result$color, "red")
    })
  })
})
```

## Unit Tests

Test non-reactive utility and helper functions directly with `expect_*`:

```r
describe("scatter_plot()", {
  it("returns a ggplot object", {
    p <- scatter_plot(mtcars, x = "wt", y = "mpg", color = "cyl")
    expect_s3_class(p, "ggplot")
  })

  it("errors informatively on missing columns", {
    expect_error(
      scatter_plot(mtcars, x = "nope", y = "mpg", color = "cyl"),
      "nope"
    )
  })
})
```

## Module Integration Tests with `testServer()`

`shiny::testServer()` lets you test server-side reactive logic without a browser. The key patterns:

**Set inputs and flush reactivity:**

```r
shiny::testServer(mod_scatter_server, args = list(vals = shiny::reactive(list(
  x = "wt", y = "mpg", color = "cyl", size = 2, alpha = 0.5
))), {
  session$flushReact()
  expect_s3_class(output$scatterplot, "json")
})
```

**Check returned values from a module:**

```r
shiny::testServer(mod_var_input_server, {
  session$setInputs(var = "hp", color = "blue")
  session$flushReact()
  result <- session$returned()
  expect_type(result, "list")
  expect_named(result, c("var", "color"))
})
```

**Key `testServer()` methods:**

| Method | Purpose |
|---|---|
| `session$setInputs(...)` | Simulate user input changes |
| `session$flushReact()` | Force reactive graph to update |
| `session$returned()` | Capture the module's `return()` value |
| `output$<id>` | Inspect rendered output (returns JSON string for plots/tables) |

**Parameterize with `args = list()`** to test multiple scenarios efficiently:

```r
test_configs <- list(
  list(x = "wt",  y = "mpg",  color = "cyl"),
  list(x = "hp",  y = "disp", color = "gear")
)

lapply(test_configs, function(cfg) {
  shiny::testServer(mod_scatter_server,
    args = list(vals = shiny::reactive(cfg)), {
    session$flushReact()
    expect_s3_class(output$scatterplot, "json")
  })
})
```

## Smoke Tests

Always include a smoke test that `launch_app()` returns a valid Shiny app object without errors:

```r
# tests/testthat/test-launch_app.R
describe("launch_app()", {
  it("returns a shiny.appobj", {
    app <- launch_app()
    expect_s3_class(app, "shiny.appobj")
  })
})
```

## Test Fixtures and Helpers

**Fixtures** (static test data) live in `tests/testthat/fixtures/`. Load them with:

```r
# in a test file
test_data <- readRDS(testthat::test_path("fixtures", "test_data.rds"))
```

Create fixtures with:

```r
usethis::use_test_helper("fixtures")
# or write directly:
saveRDS(some_df, testthat::test_path("fixtures", "test_data.rds"))
```

**Helpers** (shared setup functions) live in `tests/testthat/helper-<name>.R` and are sourced automatically by testthat before tests run:

```r
# tests/testthat/helper-app.R
make_test_data <- function(n = 50) {
  data.frame(
    x = rnorm(n),
    y = rnorm(n),
    group = sample(letters[1:3], n, replace = TRUE)
  )
}
```

## System / End-to-End Tests with shinytest2

For full browser-driven tests, add `shinytest2` to `Suggests` and initialize:

```r
usethis::use_package("shinytest2", type = "Suggests")
shinytest2::use_shinytest2()
```

Record a test interactively:

```r
shinytest2::record_test(launch_app())
```

A typical recorded test:

```r
# tests/testthat/test-app-shinytest2.R
library(shinytest2)

test_that("app loads and plot updates on input change", {
  app <- AppDriver$new(launch_app(), name = "smoke")
  app$set_inputs("input_id-var" = "hp")
  app$expect_screenshot()
  app$stop()
})
```

Use `app$expect_values()` instead of `app$expect_screenshot()` for headless/CI environments where screenshot comparison is fragile.

## Test Coverage

Check overall package coverage:

```r
devtools::test_coverage()
```

Target: cover all exported functions and every module's server logic. Aim for 80%+ coverage on logic-heavy files; UI-only code can be lower.

## Critical rules

- `session$flushReact()` is required after `session$setInputs()` when the reactive graph has intermediate dependencies; skipping it causes stale values.
- `output$<id>` in `testServer()` returns a JSON string for plots and tables, not R objects; use `expect_type(output$plot, "character")` rather than checking for a ggplot.
- Do not use `shiny::testServer()` to test UI functions (`mod_<name>_ui()`); those return tagLists and are tested directly with `expect_s3_class(mod_foo_ui("id"), "shiny.tag.list")`.
- Keep fixtures small; large test data slows the suite and is fragile if the data format changes.
- Place `withr::local_options(shiny.testmode = TRUE)` in `tests/testthat/setup.R` to suppress Shiny's startup messages during the test run.

## Common follow-up skills

`r-structure-shiny` for module patterns being tested, `r-defensive-prog` for error handling to cover in tests.
