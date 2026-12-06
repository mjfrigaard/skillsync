---
name: r-defensive-prog
description: >
  Adds defensive programming to R Shiny app-packages with tryCatch(),
  withCallingHandlers(), and Shiny's validate() and need(): where to handle
  errors, how to pair handling with logging, and what not to wrap. Use when
  adding error handling, choosing between tryCatch() and
  withCallingHandlers(), validating Shiny inputs, or tracking down silent
  failures in reactive code.
---

# r-defensive-prog

## Purpose

Apply defensive programming patterns to R Shiny app-package using `tryCatch()`, `withCallingHandlers()`, and Shiny's `validate()`/`need()`. Covers where to add error handling, how to pair it with logging, and what not to wrap.

## Source

Shiny debugging: https://shiny.posit.co/r/articles/improve/debugging/  
Mastering Shiny, user feedback and validation: https://mastering-shiny.org/action-feedback.html  
Style and workflow: tidyverse style guide (https://github.com/tidyverse/style), R for Data Science (https://r4ds.hadley.nz/)

---

## When to use this skill

The user wants to add error handling to a Shiny app-package, is deciding between `tryCatch()` and `withCallingHandlers()`, needs Shiny-specific input validation, or is seeing silent failures in reactive contexts.

---

## When to use defensive programming

Apply `tryCatch()` at system boundaries: places where the code calls something outside its own control. This includes reading external data, calling APIs, reading files, and operations that depend on user-supplied input.

Do not wrap every function call. Internal package logic that is fully within the developer's control does not need `tryCatch()`. Over-wrapping obscures real errors and makes debugging harder.

Boundaries that warrant defensive programming:
- File reads and writes (`readr::read_csv()`, `fst::read_fst()`)
- Database queries
- HTTP requests
- `system.file()` calls that might return `""`
- User-uploaded files in Shiny
- Any operation that could fail differently in production versus development

---

## Step-by-step workflow

### 1. Basic tryCatch() pattern

The standard shape: attempt the operation, catch errors, log them, return a safe fallback.

```r
result <- tryCatch(
  expr  = {
    readr::read_csv(path)
  },
  error = function(e) {
    log_error("Failed to read data from {path}: {conditionMessage(e)}")
    NULL
  }
)
```

Always log the error message with `conditionMessage(e)`. Always return a typed fallback (not missing).

### 2. Catching warnings without stopping execution

Use `withCallingHandlers()` when a warning should be logged but execution should continue. Unlike `tryCatch()`, it does not unwind the call stack.

```r
result <- withCallingHandlers(
  expr = {
    some_function_that_may_warn()
  },
  warning = function(w) {
    log_warn("Warning in some_function_that_may_warn: {conditionMessage(w)}")
    invokeRestart("muffleWarning")
  }
)
```

Use `tryCatch()` for errors. Use `withCallingHandlers()` for warnings you want to muffle without aborting.

### 3. Data loading in module servers

Wrap reactive data sources at the point where they first load external data. Keep the reactive expression clean by extracting the loading logic into a named function.

```r
load_movies <- function(path) {
  tryCatch(
    expr  = fst::read_fst(path),
    error = function(e) {
      log_error("Could not load movies data from {path}: {conditionMessage(e)}")
      data.frame()
    }
  )
}

mod_scatter_server <- function(id, data) {
  moduleServer(id, function(input, output, session) {
    movies <- reactive({
      path <- system.file("extdata", "movies.fst", package = "mypkg")
      load_movies(path)
    })
  })
}
```

This keeps the module server readable and makes `load_movies()` independently testable.

### 4. Shiny input validation with validate() and need()

For reactive outputs that depend on user input, use `validate()` and `need()` instead of `tryCatch()`. This produces a styled message in the UI rather than a silent failure or a red error panel.

```r
output$plot <- renderPlot({
  validate(
    need(input$x != "",     "Select a variable for the x-axis."),
    need(input$y != "",     "Select a variable for the y-axis."),
    need(nrow(data()) > 0,  "No data available for the current selection.")
  )
  scatter_plot(data(), input$x, input$y)
})
```

Rules for `validate()`:
- Use it for conditions the user can correct (empty inputs, no rows after filtering).
- Do not use it for system errors (file not found, network failure). Those go in `tryCatch()`.
- The message string is shown directly in the UI, so write it for the user, not the developer.

### 5. Defensive loading in app.R

The root `app.R` already uses `tryCatch()` to handle both installed and development states. This is the canonical pattern and should not be modified:

```r
withr::with_options(
  new = list(shiny.autoload.r = FALSE),
  code = {
    if (!interactive()) {
      sink(stderr(), type = "output")
      tryCatch(
        expr  = { library(mypkg) },
        error = function(e) { pkgload::load_all() }
      )
    } else {
      pkgload::load_all()
    }
    mypkg::launch_app(options = list(test.mode = TRUE))
  }
)
```

### 6. Pairing tryCatch() with logger

Every caught error should produce a `log_error()` call. Every warning that is muffled should produce a `log_warn()` call. This is the contract: if you catch it, you log it.

```r
parse_upload <- function(file) {
  tryCatch(
    expr = {
      log_debug("Parsing uploaded file: {file$name}")
      readr::read_csv(file$datapath)
    },
    error = function(e) {
      log_error("Failed to parse upload '{file$name}': {conditionMessage(e)}")
      NULL
    },
    warning = function(w) {
      log_warn("Warning while parsing '{file$name}': {conditionMessage(w)}")
      readr::read_csv(file$datapath, show_col_types = FALSE)
    }
  )
}
```

### 7. system.file() guard

`system.file()` returns `""` when a file is not found. Always check the return value before using the path.

```r
get_data_path <- function(filename) {
  path <- system.file("extdata", filename, package = "mypkg")
  if (nchar(path) == 0L) {
    log_error("File not found in installed package: extdata/{filename}")
    stop("Could not locate ", filename, " in mypkg installation.")
  }
  path
}
```

---

## Critical rules

- Apply `tryCatch()` at system boundaries only. Do not wrap internal helper functions that have no external dependencies.

- Always log inside the error handler. A silent catch is a hidden bug.

- Use `validate()`/`need()` for user-correctable conditions in reactive outputs. Use `tryCatch()` for system-level failures.

- Return a typed fallback from every error handler (`NULL`, `data.frame()`, `character(0)`). Never return nothing implicitly.

- Do not suppress warnings with `suppressWarnings()` without first understanding why the warning occurs. Use `withCallingHandlers()` to log the warning before muffling it.

- `conditionMessage(e)` extracts the error text from a condition object. Always use it in log messages, not `e$message` (which can fail on non-standard conditions).

---

## Common follow-up skills

- `r-logging` — configure the logger package that pairs with `tryCatch()`

- `r-structure-shiny` — where module servers and `launch_app()` live
