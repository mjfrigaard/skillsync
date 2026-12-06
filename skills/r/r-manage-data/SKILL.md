---
name: r-manage-data
description: >
  Stores, accesses, and documents data in an R Shiny app-package across
  data/, inst/extdata/, and data-raw/, including preparation scripts and
  @format documentation. Use when bundling a dataset, deciding where a .csv,
  .rda, or .fst file goes, reading data files after installation, or fixing
  data-not-found errors after devtools::install().
---

# r-manage-data

## Purpose

Store, access, and document data in a Shiny app-package. Covers the three storage locations, when to use each, how to create data preparation scripts, and how to write dataset documentation.

## Source

R Packages, data: https://r-pkgs.org/data.html  
usethis: https://usethis.r-lib.org/  
Style and workflow: tidyverse style guide (https://github.com/tidyverse/style), R for Data Science (https://r4ds.hadley.nz/)

---

## When to use this skill

- User wants to bundle a dataset with their app-package
- User is unsure where to put a `.csv`, `.rda`, or `.fst` file
- User asks how to access data files after the package is installed
- User wants to document a dataset with `@format`
- User is getting errors about data not being found after `devtools::install()`

---

## Three storage locations

| Location | Format | Use when | Installed? |
|---|---|---|---|
| `data/` | `.rda` / `.RData` | R objects used directly in app code | Yes — lazy-loaded |
| `inst/extdata/` | Any (`.csv`, `.fst`, `.xlsx`) | Non-R formats or large files | Yes — via `system.file()` |
| `data-raw/` | Anything | Raw inputs and preparation scripts | No |

**Decision rule:**
- R object (`.rda`) referenced by name in app code → `data/`
- Any file that is not an R object (`.csv`, `.fst`, `.xlsx`, `.parquet`, etc.) → `inst/extdata/`
- Source files and prep scripts → `data-raw/`

This rule is absolute: all external data files go in `inst/extdata/`, regardless of size or frequency of access. The only files that belong in `data/` are R objects saved with `usethis::use_data()`.

Access any file in `inst/extdata/` after installation with `system.file()`:

```r
path <- system.file("extdata", "movies.csv", package = "mypkg")
```

---

## `data/` — Lazy-loaded R objects

### Add an R object to `data/`

```r
# Load raw data into the global environment first

load("movies.RData")        # or: movies <- readr::read_csv("movies.csv")

# Save as .rda in data/

usethis::use_data(movies)   # creates data/movies.rda
```

`use_data()` automatically:
- Creates the `data/` directory
- Adds `LazyData: true` to DESCRIPTION
- Saves the object as `data/movies.rda`

### Enable lazy-loading

Verify `DESCRIPTION` contains:

```
LazyData: true
```

With `LazyData: true`, datasets are available by name after `library(mypkg)` without an explicit `data()` call.

### Overwrite an existing dataset

```r
usethis::use_data(movies, overwrite = TRUE)
```

---

## `data-raw/` — Preparation scripts

Create a reproducible preparation script alongside raw data:

```r
usethis::use_data_raw("movies")
# Creates: data-raw/movies.R

```

Template structure for `data-raw/movies.R`:

```r
## Preparation script for movies dataset

## Source: OMDb API export

movies_raw <- readr::read_csv("data-raw/movies_raw.csv")

movies <- movies_raw |>
  dplyr::filter(!is.na(score)) |>
  dplyr::mutate(year = as.integer(year))

usethis::use_data(movies, overwrite = TRUE)
```

Rules:
- Keep raw source files in `data-raw/` alongside the prep script.
- Always end prep scripts with `usethis::use_data(..., overwrite = TRUE)`.
- `data-raw/` is listed in `.Rbuildignore` automatically — it is NOT installed.

---

## `inst/extdata/` — External format files

For `.csv`, `.fst`, `.feather`, or other non-R formats:

```r
# Create the directory

dir.create("inst/extdata", recursive = TRUE)

# Copy or write files there

fst::write_fst(movies, "inst/extdata/movies.fst")
```

### Access after installation

```r
path <- system.file("extdata", "movies.fst", package = "mypkg")
movies <- fst::read_fst(path)
```

**Important:** `system.file()` only resolves correctly after `devtools::install()`. During development, construct the path manually or use `pkgload::package_file()`.

Use `fs::dir_tree(system.file(package = "mypkg"))` to inspect the installed package layout.

---

## Documenting datasets

Create `R/data.R` (or one file per dataset). The file ends with the dataset name in quotes — no function definition.

```r
#' Movies dataset
#'
#' A dataset of 651 films used in the moviesApp examples, adapted from the
#' Mastering Shiny movie explorer application.
#'
#' @format A data frame with 651 rows and 34 variables:
#' \describe{
#'   \item{title}{Movie title (character)}
#'   \item{year}{Year of release (integer)}
#'   \item{score}{Audience score, 0--100 (numeric)}
#'   \item{genre}{Primary genre (character)}
#'   \item{mpaa_rating}{MPAA rating: G, PG, PG-13, R, NC-17 (character)}
#' }
#'
#' @source Derived from the OMDb API; originally used in Mastering Shiny.
"movies"
```

Rules:
- Always include `@format` — document every column with type in parentheses.
- Use `\describe{}` and `\item{col}{desc}` (LaTeX notation, not markdown).
- End with the dataset name in quotes. No function call follows.
- Run `devtools::document()` to generate the `.Rd` help file.

### Documenting multiple datasets in one file

```r
#' @rdname movies
#' @format NULL
"movies_tidy"
```

Use `@rdname` to group related datasets on the same help page.

---

## Generating the help page

```r
devtools::document()
?movies    # preview the generated help page
```

---

## Installed package layout

After `devtools::install()`, the data folder layout changes:

| Source | Installed |
|---|---|
| `data/movies.rda` | `R/movies.rdb`, `R/movies.rdx` (lazy-load database) |
| `inst/extdata/movies.fst` | `extdata/movies.fst` (note: `inst/` prefix dropped) |
| `data-raw/` | Not installed |

Always use `system.file()` to construct paths to `extdata/` files — never hardcode paths.

---

## Common pitfalls

| Mistake | Fix |
|---|---|
| Forgetting `LazyData: true` | `usethis::use_data()` sets it automatically; verify in DESCRIPTION |
| Using `system.file()` before install | Run `devtools::install()` first |
| Hardcoding `inst/extdata/file.csv` as a path | Use `system.file("extdata", "file.csv", package = "mypkg")` |
| Large `.rda` file in `data/` | Move to `inst/extdata/` in a faster format (`.fst`, `.feather`) |
| No `@format` in dataset docs | Add `\describe{}` block; `R CMD check` warns if missing |

---

## Common follow-up skills

- `r-document-pkg` — full roxygen2 documentation patterns including `@format`
- `r-manage-resources` — storing other non-data files in `inst/`
