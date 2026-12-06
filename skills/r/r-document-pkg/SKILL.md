---
name: r-document-pkg
description: >
  Documents R functions, Shiny modules, and datasets in an app-package with
  roxygen2: required tags, module patterns, data documentation, and keeping
  NAMESPACE in sync. Use when adding or fixing roxygen2 docs, choosing tags
  such as @export, @noRd, or @importFrom, documenting a dataset, or fixing R
  CMD check documentation and NAMESPACE errors.
---

# r-document-pkg

## Purpose

Document R functions, Shiny modules, and datasets in an app-package using `roxygen2`. Covers required tags, module-specific patterns, data documentation, and how to keep the NAMESPACE in sync.

## Source

R Packages, function documentation: https://r-pkgs.org/man.html  
roxygen2: https://roxygen2.r-lib.org/  
Style and workflow: tidyverse style guide (https://github.com/tidyverse/style), R for Data Science (https://r4ds.hadley.nz/)

---

## When to use this skill

- User needs to add or fix documentation for functions/modules
- User is getting NAMESPACE or `R CMD check` errors related to missing documentation
- User asks which `roxygen2` tags to use
- User wants to document a dataset
- User asks how `@export`, `@noRd`, or `@importFrom` work

---

## Enabling markdown in roxygen2

Add this line to `DESCRIPTION` once, then use markdown freely in all comment blocks:

```
Config/roxygen2/markdown: TRUE
```

With markdown enabled, use standard syntax anywhere in a roxygen2 block:

| Element | Syntax | Example |
|---|---|---|
| Inline code | backticks | `` `data.frame` `` |
| Bold | `**text**` | `**reactive expression**` |
| Italic | `*text*` | `*optional*` |
| Hyperlink | `[text](url)` | `[ggplot2](https://ggplot2.tidyverse.org/)` |
| Function cross-reference | `[pkg::fun()]` | `[shiny::moduleServer()]` |
| Unordered list | `- item` | use in `@section` and `@description` |

Markdown is especially useful inside `@section` blocks, where headings, bold text, and lists help structure detailed explanations.

---

## Core tag reference

| Tag | Purpose |
|---|---|
| `@title` | One-line summary (first line of block, no tag needed) |
| `@description` | Paragraph description (second paragraph, no tag needed) |
| `@param name desc` | Document each argument |
| `@return` | Describe the return value (type, class, structure) |
| `@examples` | Executable example code |
| `@export` | Make function part of the public API |
| `@noRd` | Keep roxygen2 comment but do NOT generate a `.Rd` file |
| `@keywords internal` | Export but hide from package index |
| `@seealso` | Link to related functions |
| `@family name` | Group functions by topic |
| `@inheritParams source fun` | Inherit parameter docs from another function |
| `@section Title:` | Add a named section with additional detail below the description |

**Critical rule (roxygen2 8.0.0+):** Tag values must **start on the same line** as the tag.

```r
# CORRECT

#' @return A ggplot2 object

# WRONG — causes a warning

#' @return
#' A ggplot2 object
```

---

## Documenting a utility function

```r
#' Scatter plot
#'
#' Creates a scatter plot of two numeric variables.
#'
#' @param df A data frame
#' @param x_var Column name for the x-axis (string)
#' @param y_var Column name for the y-axis (string)
#'
#' @return A \code{ggplot2} object
#'
#' @examples
#' scatter_plot(mtcars, "wt", "mpg")
#'
#' @export
scatter_plot <- function(df, x_var, y_var) { ... }
```

For functions that launch Shiny or require an interactive session, wrap examples in `if (interactive())` so they do not execute during `R CMD check`:

```r
#' @examples
#' if (interactive()) {
#'   launch_app()
#' }
#'
#' @export
launch_app <- function(options = list()) { ... }
```

---

## Documenting Shiny modules

Use `@seealso` to link UI and server pairs. Use `@family` to group all modules together. Use `@inheritParams` to share the `id` parameter doc.

```r
#' Scatter plot module UI
#'
#' @param id Module namespace ID
#'
#' @seealso [mod_scatter_server()]
#' @family scatter module
#'
#' @export
mod_scatter_ui <- function(id) { ... }

#' Scatter plot module server
#'
#' @inheritParams mod_scatter_ui
#' @param data A reactive data frame
#'
#' @seealso [mod_scatter_ui()]
#' @family scatter module
#'
#' @export
mod_scatter_server <- function(id, data) { ... }
```

Rules:
- Always link UI → server and server → UI with `@seealso`.
- Use `@inheritParams` for the shared `id` parameter rather than repeating the same `@param id` in every module function.
- `@family` groups appear together in the package documentation index.

### @inheritParams filtering (roxygen2 8.0.0+)

When a server function shares `id` with the UI function but not its reactive arguments, use filtering to inherit only the parameters that apply.

Inherit only specific parameters by listing them explicitly:

```r
#' @inheritParams mod_scatter_ui id
```

Inherit everything except specific parameters by prefixing with `-`:

```r
#' @inheritParams mod_scatter_ui -var_inputs
```

This prevents server-only arguments (reactive inputs, session objects) from appearing in the UI function's help file and vice versa.

### @section for additional detail

Use `@section` to add a named block below the description for information that does not fit in `@param`, `@return`, or `@details`. The section title ends with a colon.

```r
#' @section Inputs:
#' This function expects inputs provided via the `shiny` session namespace:
#'
#' - `x`: Variable for the x-axis.
#' - `y`: Variable for the y-axis.
#' - `alpha`: Transparency level of points (0-1).
#'
#' @section Outputs:
#' Returns a **reactive expression** containing a named list of selected inputs.
```

Multiple `@section` tags are allowed in one block. Use markdown formatting (bold, lists, inline code) freely inside sections.

---

## Documenting internal functions

Use `@noRd` for helper functions that users should not call directly:

```r
#' Format a plot title
#'
#' @param x A string
#'
#' @noRd
format_title <- function(x) { ... }
```

Use `@keywords internal` when the function must be exported (e.g., for testing) but should not appear in the package index:

```r
#' @keywords internal
#' @export
internal_helper <- function() { ... }
```

---

## Documenting the standalone app function

```r
#' Launch the application
#'
#' @param options A named list of Shiny options passed to [shiny::shinyApp()].
#'   Use \code{list(test.mode = TRUE)} to enable test exports.
#' @param run Where to launch: \code{"p"} (viewer pane), \code{"w"} (window),
#'   \code{"b"} (browser). RStudio only.
#'
#' @return A \code{shiny.appobj}
#' @export
launch_app <- function(options = list(), run = "p") { ... }
```

---

## Documenting datasets

Create `R/data.R` (or one file per dataset). The dataset name in quotes at the end is required.

```r
#' Movies dataset
#'
#' A sample dataset of movies used in app examples.
#'
#' @format A data frame with 651 rows and 34 variables:
#' \describe{
#'   \item{title}{Movie title (character)}
#'   \item{year}{Release year (integer)}
#'   \item{score}{Audience score 0–100 (numeric)}
#' }
"movies"
```

Rules:
- Always include `@format` with `\describe{}` and `\item{}` for every column.
- End the block with the dataset name in quotes — no function definition follows.
- Multiple datasets can share a file; use `@rdname` to group them.

---

## Package-level documentation

Create a single `R/mypkg-package.R` file:

```r
usethis::use_package_doc()
```

This generates a stub that roxygen2 uses to populate the `?mypkg` help page.

---

## Generating documentation

The development loop for documentation is load then document. Run both after any change to `R/` files or roxygen2 comments:

Load code (Ctrl/Cmd + Shift + L):

```r
devtools::load_all()
```

Document (Ctrl/Cmd + Shift + D):

```r
devtools::document()
```

Then preview the help file to confirm the output looks correct:

```r
?scatter_plot
```

Check whether `.Rd` files are out of date before committing (useful in CI or pre-commit hooks):

```r
roxygen2::needs_roxygenize(".")  # returns TRUE if regeneration is needed
```

---

## NAMESPACE rules

- `@export` → adds `export(function_name)` to NAMESPACE
- `@importFrom pkg fun` → adds `importFrom(pkg, fun)` to NAMESPACE
- `@import pkg` → adds `import(pkg)` to NAMESPACE (use sparingly — only for shiny)
- **Never edit NAMESPACE manually** — always regenerate with `devtools::document()`

---

## What to export vs. not export

| Export? | Tag | Use for |
|---|---|---|
| Yes | `@export` | `launch_app()`, module UI/server, utility functions users call |
| No | `@noRd` | Internal helpers, private logic |
| Hidden | `@keywords internal` + `@export` | Functions needed externally (tests) but not for end users |

Start conservative — it is easier to add exports later than to remove them.

---

## Common follow-up skills

- `r-manage-deps` — keep DESCRIPTION Imports in sync with NAMESPACE imports
- `r-scaffold-pkg` — set up initial package structure before documenting
