---
name: r-logging
description: >
  Adds structured logging to R Shiny app-packages with the logger package:
  package setup, choosing log levels, placing log calls in modules and
  reactive contexts, and configuring appenders for development and
  production. Use when adding logging, picking a log level, writing logs to
  files, or deciding where log calls belong.
---

# r-logging

## Purpose

Add structured logging to R Shiny app-packages using the `logger` package. Covers package-level setup, log level selection, placement of log calls in modules and reactive contexts, and appender configuration for development and production.

## Source

`logger` package documentation: https://daroczig.github.io/logger/  
Mastering Shiny, packages: https://mastering-shiny.org/scaling-packaging.html  
Style and workflow: tidyverse style guide (https://github.com/tidyverse/style), R for Data Science (https://r4ds.hadley.nz/)

---

## When to use this skill

The user wants to add logging to a Shiny app-package, is asking which log level to use, needs to configure file-based logging, or wants to know where to place log calls in modules and reactive contexts.

---

## Step-by-step workflow

### 1. Declare the dependency

```r
usethis::use_package("logger")
```

This adds `logger` to the `Imports` field in DESCRIPTION.

### 2. Configure the logger in `.onLoad()`

Create or update `R/mypkg-package.R`. The package author sets the formatter; the user controls threshold and appender.

```r
#' @keywords internal
"_PACKAGE"

#' @import shiny
#' @importFrom logger log_info log_warn log_error log_debug log_fatal
NULL

.onLoad <- function(libname, pkgname) {
  logger::log_formatter(logger::formatter_glue, namespace = pkgname)
  logger::log_threshold(logger::INFO,           namespace = pkgname)
}
```

Rules:
- `formatter_glue` enables `{variable}` interpolation in all log messages.
- `log_threshold(INFO)` is the correct default for production; switch to `DEBUG` during development.
- The `namespace = pkgname` argument ensures log configuration is scoped to the package and does not affect other packages using logger.
- Import only the specific log-level functions used, not the entire namespace.

### 3. Set the log level for development

In an interactive session during development, lower the threshold to see debug messages:

```r
logger::log_threshold(logger::DEBUG, namespace = "mypkg")
```

Restore before shipping:

```r
logger::log_threshold(logger::INFO, namespace = "mypkg")
```

### 4. Add log calls to `launch_app()`

Log app startup and shutdown. This is the most important place to confirm the app is running.

```r
#' @export
launch_app <- function(options = list()) {
  log_info("Launching {getNamespaceName(environment())} app")

  shinyApp(
    ui     = app_ui(),
    server = app_server,
    options = options
  )
}
```

### 5. Add log calls to module servers

Log at the boundaries of meaningful operations: when a module starts, when reactive inputs change, and when an error occurs.

```r
mod_scatter_server <- function(id, data) {
  moduleServer(id, function(input, output, session) {
    log_debug("mod_scatter_server initialized: id = {id}")

    output$plot <- renderPlot({
      log_debug("Rendering scatter plot: x = {input$x}, y = {input$y}")
      scatter_plot(data(), input$x, input$y)
    }) |> bindEvent(input$x, input$y)
  })
}
```

### 6. Log level guide

Use the narrowest level that is appropriate.

| Level | Function | When to use |
|---|---|---|
| FATAL | `log_fatal()` | Unrecoverable error; app cannot continue |
| ERROR | `log_error()` | Operation failed; caught by tryCatch |
| WARN | `log_warn()` | Unexpected condition that does not stop execution |
| INFO | `log_info()` | High-level milestones: app start, session start/end, significant user actions |
| DEBUG | `log_debug()` | Developer-facing detail: reactive triggers, module initialization, input values |
| TRACE | `log_trace()` | Very verbose; rarely used in production |

### 7. Configure file-based logging for production

Add a second appender that writes to a log file alongside the console. Do this in `launch_app()` or in a dedicated `configure_logging()` helper:

```r
configure_logging <- function(log_file = NULL) {
  if (!is.null(log_file)) {
    logger::log_appender(
      logger::appender_tee(log_file),
      namespace = "mypkg"
    )
    log_info("File logging enabled: {log_file}")
  }
}
```

Call it from `launch_app()`:

```r
launch_app <- function(options = list(), log_file = NULL) {
  configure_logging(log_file)
  log_info("Launching mypkg app")
  shinyApp(ui = app_ui(), server = app_server, options = options)
}
```

### 8. Log session lifecycle events

In `app_server()`, log when a user session starts and ends:

```r
app_server <- function(input, output, session) {
  log_info("Session started: {session$token}")

  session$onSessionEnded(function() {
    log_info("Session ended: {session$token}")
  })

  mod_scatter_server("scatter", data = reactive(movies))
}
```

### 9. Regenerate documentation and verify

After adding `@importFrom` tags to `R/mypkg-package.R`:

```r
devtools::document()
devtools::load_all()
```

Confirm the logger initialises without error and that `INFO`-level messages appear when you call `launch_app()`.

---

## Critical rules

- Never call `library(logger)` inside package code. Use `logger::` namespacing or `@importFrom` tags.
- Always scope `log_threshold()`, `log_appender()`, and `log_formatter()` to `namespace = pkgname` in `.onLoad()`. Never set them on the global namespace from package code.
- Use `formatter_glue` as the formatter. This is the only formatter that supports `{variable}` interpolation without extra syntax.
- Do not log sensitive user data (input values that could contain personal information). Log input names and types, not values.
- Pair `log_error()` with `tryCatch()`. A caught error that is not logged is invisible to diagnostics.

---

## Common follow-up skills

- `defensive-prog` — pair log calls with tryCatch() for complete error handling
- `structure-shiny` — where modules and launch_app() live in the package
