---
name: r-manage-deps
description: >
  Declares, audits, and manages dependencies in an R Shiny app-package
  across DESCRIPTION and NAMESPACE: Imports, Depends, or Suggests; @import,
  @importFrom, or pkg::fun(); and keeping both files in sync. Use when
  adding a package call to R/ code, fixing R CMD check errors about
  undeclared dependencies, or auditing what a package depends on.
---

# r-manage-deps

## Purpose

Declare, audit, and manage package dependencies in a Shiny app-package. Covers the two-level dependency system (DESCRIPTION and NAMESPACE), import strategies, and how to keep both files in sync.

## Source

R Packages, dependencies in practice: https://r-pkgs.org/dependencies-in-practice.html  
usethis: https://usethis.r-lib.org/  
Style and workflow: tidyverse style guide (https://github.com/tidyverse/style), R for Data Science (https://r4ds.hadley.nz/)

---

## When to use this skill

- User adds a new package call (e.g., `ggplot2::ggplot()`) to their R/ code
- User is getting `R CMD check` errors about undeclared or missing dependencies
- User asks about `@import` vs `@importFrom` vs `pkg::fun()`
- User is unsure whether to use `Imports`, `Depends`, or `Suggests`
- User wants to audit what their package depends on

---

## The two-level dependency system

Dependencies are managed at two levels that must stay in sync:

| Level | File | Controls |
|---|---|---|
| Package | `DESCRIPTION` | Which packages must be installed |
| Function | `NAMESPACE` | Which functions are imported into the package environment |

`devtools::check()` will error if a package appears in NAMESPACE but not in DESCRIPTION.

---

## Adding a dependency (standard workflow)

### Step 1 — Add to DESCRIPTION

```r
usethis::use_package("ggplot2")          # adds to Imports
usethis::use_package("testthat", "Suggests")  # for test-only deps
```

Never edit DESCRIPTION by hand for this — `use_package()` handles formatting correctly.

### Step 2 — Use in R/ code

Prefer explicit namespacing everywhere:

```r
ggplot2::ggplot(df, ggplot2::aes(x = x, y = y))
```

### Step 3 — Regenerate NAMESPACE

```r
devtools::document()   # Ctrl/Cmd + Shift + D
```

---

## Import strategies

### Preferred: `pkg::fun()` explicit namespacing

Use this for the vast majority of dependencies:

```r
stringr::str_detect(x, pattern)
bslib::page_sidebar(...)
```

Advantages: clear origin, no NAMESPACE clutter, no risk of masking.

### Exception: `@import shiny`

Shiny has hundreds of functions used throughout app code. Explicit namespacing is impractical. Use a package-level import instead:

```r
#' @import shiny
NULL
```

Place this in `R/mypkg-package.R` or a dedicated `R/imports.R` file.

### Special case: `@importFrom` for operators

Non-standard evaluation operators and pipe-style operators cannot be namespaced with `pkg::`. Import them explicitly:

```r
#' @importFrom rlang .data
#' @importFrom magrittr %>%
NULL
```

---

## DESCRIPTION fields explained

| Field | Meaning | Use for |
|---|---|---|
| `Imports` | Required; loaded but not attached | Almost everything — default choice |
| `Depends` | Required; loaded AND attached to search path | Base R, rarely used otherwise |
| `Suggests` | Optional; enhances but not required | testthat, knitr, pkgdown |
| `LinkingTo` | Compiled code headers | C/C++ packages only |

**Rule of thumb:** Put everything in `Imports`. Use `Suggests` for test and documentation tools. Almost never use `Depends`.

---

## Exports

Exports make functions available to users who install or `library()` the package.

### Exporting a function

Add `@export` to the roxygen2 block, then run `devtools::document()`:

```r
#' @export
launch_app <- function(options = list()) { ... }
```

This adds `export(launch_app)` to NAMESPACE.

### Checking what is exported

```r
devtools::load_all()
ls(name = "package:mypkg")  # lists all exported names
```

### Export strategy for app-packages

| Export? | What |
|---|---|
| Always | `launch_app()` — primary entry point for users |
| Usually | Module UI/server functions — users may want to compose them |
| Sometimes | Utility functions with general reuse value |
| Never | Internal helpers, private state, implementation details |

Start conservative. Exports are public API — adding is easy, removing is a breaking change.

---

## Auditing dependencies

Check that DESCRIPTION and NAMESPACE are in sync:

```r
devtools::check()    # Ctrl/Cmd + Shift + E
```

Look for:
- `ERROR: object 'fun' not found` — function used but package not in DESCRIPTION
- `WARNING: no visible global binding` — function called without `pkg::` and not imported
- `NOTE: declared Imports but not used` — package in DESCRIPTION but no import in code

Check if NAMESPACE is stale:

```r
roxygen2::needs_roxygenize(".")  # TRUE if out of date
```

---

## Common pitfalls

| Mistake | Fix |
|---|---|
| Using `library(pkg)` inside `R/` code | Remove it; use `pkg::fun()` instead |
| Editing NAMESPACE manually | Delete edits; run `devtools::document()` |
| Adding to DESCRIPTION without `use_package()` | Regex formatting in DESCRIPTION is finicky; use the function |
| `@import ggplot2` for the whole package | Don't — ggplot2 has 400+ functions and this pollutes the namespace; use `ggplot2::` |
| Forgetting `Suggests` for test packages | Run `usethis::use_package("testthat", "Suggests")` |

---

## Full example: adding ggplot2 and rlang

```r
# 1. Declare package-level dependencies

usethis::use_package("ggplot2")
usethis::use_package("rlang")

# 2. In R/imports.R, import the .data pronoun

#' @importFrom rlang .data
NULL

# 3. In R/utils_plots.R, use explicit namespacing

scatter_plot <- function(df, x_var, y_var) {
  ggplot2::ggplot(df, ggplot2::aes(x = .data[[x_var]], y = .data[[y_var]])) +
    ggplot2::geom_point()
}

# 4. Regenerate NAMESPACE

devtools::document()

# 5. Verify

devtools::check()
```

---

## Common follow-up skills

- `r-document-pkg` — write the `roxygen2` blocks that drive `NAMESPACE` generation
- `r-scaffold-pkg` — set up `DESCRIPTION` before managing dependencies
