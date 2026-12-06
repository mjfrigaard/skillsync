---
name: r-manage-resources
description: >
  Serves static resources (images, CSS, JavaScript) and alternate app
  versions from inst/ in an R Shiny app-package with system.file() and
  addResourcePath(). Use when converting a www/ folder, fixing
  resource-not-found errors after install, shipping several app variants
  (bslib, Quarto), or setting up a production deployment layout.
---

# r-manage-resources

## Purpose

Include and serve static resources (images, CSS, JavaScript) and alternative app versions in a Shiny app-package via the `inst/` folder. Covers `system.file()`, `addResourcePath()`, and how to structure multiple app variants.

## Source

R Packages, other components (`inst/`): https://r-pkgs.org/misc.html  
Shiny, CSS: https://shiny.posit.co/r/articles/build/css/  
Style and workflow: tidyverse style guide (https://github.com/tidyverse/style), R for Data Science (https://r4ds.hadley.nz/)

---

## When to use this skill

- User has a `www/` folder with images or CSS in a Shiny project and needs to convert it
- User is getting "resource not found" errors after installing the package
- User wants to include multiple versions of the app (e.g., a bslib layout, a Quarto version)
- User asks how `system.file()` works or why their path resolves to `""`
- User wants a production deployment layout

---

## The `inst/` folder

Everything placed in `inst/` is:
- Included in the installed package
- Accessible via `system.file()`
- Stripped of the `inst/` prefix after installation

```
Source (development):       Installed (what R sees):
inst/www/logo.png    →      www/logo.png
inst/extdata/data.fst →     extdata/data.fst
inst/prod/app/app.R  →      prod/app/app.R
```

Reserved names that **cannot** be used inside `inst/`: `R/`, `data/`, `man/`, `help/`, `html/`, `Meta/`.

---

## Serving static files (images, CSS, JavaScript)

### Step 1 — Move `www/` into `inst/`

```r
# From the shell or R:

dir.create("inst/www", recursive = TRUE)
# Move existing www/ contents to inst/www/

```

### Step 2 — Register with `addResourcePath()` in the UI

```r
app_ui <- function() {
  addResourcePath(
    prefix = "www",
    directoryPath = system.file("www", package = "mypkg")
  )
  fluidPage(
    tags$img(src = "www/logo.png"),
    tags$link(rel = "stylesheet", href = "www/styles.css")
  )
}
```

Rules:
- Call `addResourcePath()` **before** any UI element that references the resource.
- The `prefix` in `addResourcePath()` matches the `src` / `href` prefix in UI calls.
- `system.file()` requires `package = "mypkg"` — it will return `""` (empty string) if the package is not installed.

### Step 3 — Install before testing

```r
devtools::install()   # Ctrl/Cmd + Shift + B
```

`system.file()` only resolves correctly after installation. During development, verify paths with:

```r
system.file("www", "logo.png", package = "mypkg")
# Should return a non-empty string if installed correctly

```

---

## `system.file()` usage patterns

```r
# Get path to a single file

system.file("extdata", "movies.fst", package = "mypkg")

# Get path to a directory

system.file("www", package = "mypkg")

# Inspect the full installed layout

fs::dir_tree(system.file(package = "mypkg"))
```

If `system.file()` returns `""`, the file does not exist at that path in the installed package — check spelling and that `devtools::install()` was run after adding the file.

---

## Alternative app versions

Store alternative layouts or datasets in named subfolders of `inst/`. Launch them with `shinyAppDir()`.

### Folder layout

```
inst/
├── www/                  # shared static resources
├── extdata/              # external data files
├── bslib/                # bslib layout variant
│   └── app.R
├── tidy-movies/          # alternative dataset variant
│   ├── R/
│   ├── app.R
│   └── data.fst
└── prod/                 # production deployment
    └── app/
        └── app.R
```

### Launching an alternative app

```r
#' @export
launch_app <- function(app = NULL, options = list()) {
  if (is.null(app)) {
    shinyApp(ui = app_ui(), server = app_server, options = options)
  } else {
    app_dir <- system.file(app, package = "mypkg")
    shinyAppDir(appDir = app_dir, options = options)
  }
}
```

Usage:

```r
launch_app()                   # default app
launch_app(app = "bslib")      # bslib layout
launch_app(app = "tidy-movies") # alternative dataset
```

Document the `app` parameter with the available choices:

```r
#' @param app Which app to launch. One of \code{NULL} (default),
#'   \code{"bslib"}, or \code{"tidy-movies"}.
```

---

## Production deployment layout

Create a minimal `inst/prod/app/app.R` that loads the installed package:

```r
# inst/prod/app/app.R

library(mypkg)
mypkg::launch_app(options = list(test.mode = FALSE))
```

Update `app.R` at the package root to use this for non-interactive sessions:

```r
withr::with_options(
  new = list(shiny.autoload.r = FALSE),
  code = {
    if (!interactive()) {
      shinyAppDir(
        appDir = system.file("prod", "app", package = "mypkg")
      )
    } else {
      pkgload::load_all()
      mypkg::launch_app()
    }
  }
)
```

Deploy to shinyapps.io:

```r
rsconnect::deployApp(
  appDir = system.file("prod", "app", package = "mypkg"),
  appName = "my-app"
)
```

---

## Quarto Shiny app variant

```
inst/
└── quarto/
    ├── _quarto.yml
    ├── index.qmd
    └── www/
        └── styles.css
```

In `index.qmd`, use `system.file()` in the setup chunk:

````
```{r setup, context="setup"}
library(mypkg)
shiny::addResourcePath(
  "www",
  system.file("quarto", "www", package = "mypkg")
)
```
````

Launch:

```r
quarto::quarto_preview(system.file("quarto", "index.qmd", package = "mypkg"))
```

---

## Common pitfalls

| Mistake | Fix |
|---|---|
| Referencing `inst/www/logo.png` directly | Use `system.file("www", "logo.png", package = "mypkg")` |
| `system.file()` returns `""` | Run `devtools::install()` first; check spelling |
| `addResourcePath()` called after UI elements | Move it to the very start of the UI function |
| Storing resources in `www/` (root level) | Move to `inst/www/` so they are installed with the package |
| Using reserved folder names in `inst/` | Avoid `R/`, `data/`, `man/`, `help/`, `html/`, `Meta/` |

---

## Common follow-up skills

- `r-manage-data` — storing data files in `inst/extdata/`

- `r-structure-shiny` — `launch_app()` and `app.R` structure that calls `shinyAppDir()`
