---
name: r-structure-shiny
description: >
  Structures Shiny code inside an R package: modules, a standalone
  launch_app() function, and a deployment-ready app.R that keep the app
  testable and package-compatible. Use when adding UI and server code to a
  package, organizing modules, fixing a loadSupport() warning, writing
  launch_app(), or making app.R work both interactively and on deployment.
---

# r-structure-shiny

## Purpose

Structure R Shiny code inside an R package correctly: build modules, a standalone `launch_app()` function, and a deployment-ready `app.R`. Covers the patterns that make Shiny code testable, debuggable, and package-compatible.

## Source

Shiny modules: https://shiny.posit.co/r/articles/improve/modules/  
Mastering Shiny, modules and packages: https://mastering-shiny.org/scaling-modules.html, https://mastering-shiny.org/scaling-packaging.html  
Style and workflow: tidyverse style guide (https://github.com/tidyverse/style), R for Data Science (https://r4ds.hadley.nz/)

---

## When to use this skill

- User needs to add Shiny UI/server code to their package
- User asks how to structure modules in a package
- User is getting a `loadSupport()` warning when running their app
- User wants to create a `launch_app()` function
- User needs an `app.R` that works both interactively and during deployment

---

## Modules

Shiny modules encapsulate UI and server logic in a shared namespace. Both functions live in the same file (`R/mod_<name>.R`). Naming convention: `mod_<name>_ui()` and `mod_<name>_server()`.

```r
#' <Name> module UI
#'
#' @param id Module ID
#' @return A [shiny::tagList()]
#' @export
mod_<name>_ui <- function(id) {
  ns <- shiny::NS(id)
  shiny::tagList(
    # inputs and outputs with ns() wrapping all IDs
    shiny::selectInput(ns("var"), "Variable", choices = NULL)
  )
}

#' <Name> module server
#'
#' @param id Module ID
#' @param data A reactive data frame
#' @return A reactive list of selected values
#' @export
mod_<name>_server <- function(id, data) {
  shiny::moduleServer(id, function(input, output, session) {
    shiny::updateSelectInput(session, "var",
      choices = names(data()))

    shiny::reactive({
      list(var = input$var)
    })
  })
}
```

Modules in R app-package should use the following pattern: 

```bash
█─launch_app 
├─█─app_ui 
│ └─█─mod_<section>_ui # section UI module 
│   ├─█─mod_<utility_function>_inputs_ui # UI inputs for utility function
│   └─█─mod_<utility_function>_outputs_ui # UI outputs for utility function
└─█─app_server 
  └─█─mod_<section>_server # section server module 
    ├─█─mod_<utility_function>_inputs_server # server inputs for utility function
    └─█─mod_<utility_function>__outputs_server # server outputs for utility function
      └─█─<utility_function> # utility function
```

Each section of the app has 1) a 'master' module that contains layout functions (`layout_sidebar()`, `sidebar()`, etc.), 2) input modules for collecting the user inputs (`selectInput()`, `numericInput()`, etc.) and returning reactive values as lists 3) output modules for rendering the appropriate outputs (`value_box()`, `renderText()`, `renderUI()`, etc.), and 4) the utility functions are called within the output server functions. 

Wire modules in `app_server()` using consistent IDs:

```r
app_server <- function(input, output, session) {
  selected <- mod_<name>_server("name_id", data = shiny::reactive(dataset))
  mod_display_server("display_id", vals = selected)
}
```

Use `bslib::page_sidebar()`, `bslib::sidebar()`, `bslib::card()`, and `bslib::layout_columns()` for layout. Prefer `bslib` over base Shiny layout functions.

---

## Utility functions

Extract repeated or complex logic into standalone functions in `R/`.

```r
usethis::use_r("utils_plots")  # creates R/utils_plots.R
```

```r
#' Scatter plot helper
#'
#' @param df A data frame
#' @param x_var,y_var Column names (bare or string)
#'
#' @return A ggplot2 object
#' @export
scatter_plot <- function(df, x_var, y_var) {
  ggplot2::ggplot(df, ggplot2::aes(x = .data[[x_var]], y = .data[[y_var]])) +
    ggplot2::geom_point()
}
```

---

## Standalone app function

Every app-package should have a `launch_app()` function that wraps `shinyApp()`.

```r
usethis::use_r("launch_app")  # creates R/launch_app.R
```

```r
#' Launch the application
#'
#' @param options A list of Shiny options (e.g., \code{list(test.mode = TRUE)})
#'
#' @return A \code{shiny.appobj}
#' @export
launch_app <- function(options = list()) {
  shinyApp(
    ui     = app_ui(),
    server = app_server,
    options = options
  )
}

#' Application UI
#'
#' @return A Shiny UI definition
#' @export
app_ui <- function() {
  fluidPage(
    mod_scatter_ui("scatter")
  )
}

#' Application server
#'
#' @param input,output,session Shiny server arguments
#' @export
app_server <- function(input, output, session) {
  mod_scatter_server("scatter", data = reactive(movies))
}
```

Rules:
- Name the function `launch_app()` for consistency.
- Always include an `options` parameter — needed for `test.mode = TRUE` during testing.
- `app_ui()` and `app_server` are separate exportable functions for testability.

---

## app.R

The `app.R` file at the package root handles both interactive development and non-interactive deployment. It must:

1. Disable `loadSupport()` to suppress the Shiny warning about auto-sourcing `R/`.
2. Load development code interactively (`pkgload::load_all()`).
3. Load the installed package non-interactively (`library(pkg)`).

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

Rules:
- **Always** wrap with `withr::with_options(list(shiny.autoload.r = FALSE), ...)` to suppress the `loadSupport()` warning.
- `sink(stderr())` redirects output in non-interactive (deployment) sessions.
- The `tryCatch` fallback means the app works whether or not the package is installed.

---

## Controlling launch location (RStudio only)

Add an optional `display_type()` helper to control where the app opens:

```r
display_type <- function(run = "p") {
  if (Sys.getenv("RSTUDIO") == "1") {
    switch(run,
      "p" = .rs.invokeShinyPaneViewer,
      "w" = .rs.invokeShinyWindowViewer,
      "b" = .rs.invokeShinyWindowExternal
    )
  } else {
    NULL
  }
}
```

Then in `launch_app()`:

```r
launch_app <- function(options = list(), run = "p") {
  shinyApp(
    ui     = app_ui(),
    server = app_server,
    options = c(options, list(launch.browser = display_type(run)))
  )
}
```

---

## Key Shiny launch functions

| Function | Use when |
|---|---|
| `shinyApp(ui, server)` | Wrapping in a function (standard for app-packages) |
| `shinyAppDir(appDir)` | Launching an alternative app from `inst/` |
| `runApp()` | Called by the Run App button; triggers `loadSupport()` |

Prefer `shinyApp()` inside `launch_app()`. Never call `runApp()` directly in package code.

---

## Common follow-up skills

- `r-document-pkg` — document modules and launch function with `roxygen2`

- `r-manage-deps` — declare `shiny`, `ggplot2`, etc. in `DESCRIPTION`

- `r-manage-resources` — add images/CSS via `inst/www/`
