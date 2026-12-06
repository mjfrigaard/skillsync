---
name: r-scaffold-pkg
description: >
  Creates a new R Shiny app-package from scratch, or converts an existing
  Shiny project (app.R, R/, www/) into a package, with the minimum required
  structure in place before any app code. Use when starting a Shiny
  app-package, converting a Shiny project to a package, or asking which
  package files are needed.
---

# r-scaffold-pkg

## Purpose

Create a new R Shiny app-package from scratch, or convert an existing Shiny project into a package. Grounds the user in the minimum required structure before any Shiny or R code is written.

## Source

R Packages, the whole game: https://r-pkgs.org/whole-game.html  
R Packages, package structure: https://r-pkgs.org/structure.html  
Mastering Shiny, packages: https://mastering-shiny.org/scaling-packaging.html  
Style and workflow: tidyverse style guide (https://github.com/tidyverse/style), R for Data Science (https://r4ds.hadley.nz/)

---

## When to use this skill

- User wants to start a new Shiny app-package
- User has an existing Shiny project (`app.R`, `R/`, `www/`) and wants to convert it to a package
- User asks "how do I set up my package?" or "what files do I need?"

---

## Step-by-step workflow

### 1. Create the package

For a **new** package:

```r
usethis::create_package(
  path = getwd(),
  fields = list(
    Package  = "mypkg",
    Title    = "What the Package Does (Title Case)",
    Version  = "0.0.0.9000",
    Description = "What the package does (one paragraph).",
    License  = "MIT + file LICENSE"
  ),
  check_name = FALSE,
  roxygen    = TRUE,
  rstudio    = TRUE,
  open       = FALSE   # prevents RStudio opening a new session
)
```

For **converting** an existing Shiny project, run the same call from inside the project directory. Do NOT use `'.'` as the path — use `getwd()` to avoid a nested-project warning.

### 2. Complete the DESCRIPTION file

Seven fields are required. A valid minimum DESCRIPTION looks like this:

```
Package: mypkg
Title: What the Package Does (Title Case)
Version: 0.0.0.9000
Description: What the package does (one paragraph, ending with a period).
Author: First Last [aut, cre]
Maintainer: First Last <first.last@example.com>
License: MIT + file LICENSE
Encoding: UTF-8
```

Rules:
- Always include `Encoding: UTF-8` — required by roxygen2.
- Leave an empty final line in the file.
- `Version: 0.0.0.9000` signals a development package.
- Use `utils::person()` for Author/Maintainer when precision matters.

### 3. Configure the .Rproj file (RStudio)

Open **Tools > Project Options > Build Tools** and set:

| Field | Value |
|---|---|
| BuildType | Package |
| PackageUseDevtools | Yes |
| PackageInstallArgs | `--no-multiarch --with-keep.source` |
| PackageRoxygenize | `rd,collate,namespace` |

This enables the **Build pane** and keyboard shortcuts.

For **Positron**: no `.Rproj` needed. Open the folder directly; run devtools functions from the Terminal.

### 4. Establish the three dev habits

| Action | Keyboard shortcut | Function |
|---|---|---|
| Load code | Ctrl/Cmd + Shift + L | `devtools::load_all()` |
| Document | Ctrl/Cmd + Shift + D | `devtools::document()` |
| Install | Ctrl/Cmd + Shift + B | `devtools::install()` |

**Order matters**: Load → Document → Install. Running document before load can miss recent code changes.

### 5. Verify it works

```r
devtools::load_all()
# Output should be: ℹ Loading mypkg

```

### 6. Add a license

```r
usethis::use_mit_license()  # or use_gpl3_license(), use_cc0_license(), etc.
```

### 7. Initialize git

```r
usethis::use_git()
```

### 8. Create the four vignettes

Every Shiny app-package includes four vignettes following the Divio documentation framework. Each serves a distinct reader need and has a different structure.

Create all four:

```r
usethis::use_vignette("tutorial")
usethis::use_vignette("how-to")
usethis::use_vignette("reference")
usethis::use_vignette("explanation")
```

`usethis::use_vignette()` creates `vignettes/<name>.Rmd`, adds `knitr` to `VignetteBuilder` in DESCRIPTION, and adds `knitr` and `rmarkdown` to `Suggests`.

#### Tutorial (`vignettes/tutorial.Rmd`)

Learning-oriented. Takes a new user from installation to a working result in one complete, linear walkthrough. The reader follows along and runs the code. Do not assume prior knowledge of the package.

Required sections:
1. What you will build by the end of this tutorial.
2. Installation (`pak::pak("user/mypkg")`).
3. Launching the app with `launch_app()`.
4. A guided walk through the app's primary workflow, step by step.

#### How-to guide (`vignettes/how-to.Rmd`)

Goal-oriented. Addresses specific tasks a practitioner wants to accomplish. Assumes the reader already has the package installed and understands the basics. Write each task as a numbered procedure.

Required sections: one section per common task, each titled "How to [verb phrase]." Examples: "How to use your own dataset," "How to change the plot type," "How to deploy to shinyapps.io."

#### Reference (`vignettes/reference.Rmd`)

Information-oriented. A technical description of every exported function, module, and dataset. Accurate and complete. Prose is minimal; tables and structured descriptions are preferred.

Required sections: one section per exported function or module pair. Each section states: the function signature, its arguments and return value, and a minimal working example.

#### Explanation (`vignettes/explanation.Rmd`)

Understanding-oriented. Discusses the design decisions behind the package. Explains why the architecture is structured the way it is and what trade-offs were considered. Written in flowing prose, not step-by-step instructions.

Required sections:
1. Why the app is structured as a package rather than a standalone script.
2. The module design and how UI/server pairs are organized.
3. Data handling: why certain storage locations were chosen.
4. Any non-obvious design decisions worth explaining.

Add `vignettes/` to `.Rbuildignore` if vignettes should not be built during `R CMD check`:

```r
usethis::use_build_ignore("vignettes")
```

### 9. Create a README

Create a `README.Rmd` that renders to `README.md`. This is what users see on the package's GitHub repository page.

```r
usethis::use_readme_rmd()
```

The README must cover these four sections at minimum:

1. **Overview** — one paragraph describing what the app does.
2. **Installation** — how to install the package from GitHub using `pak` or `remotes`.
3. **Usage** — the `launch_app()` call and its key arguments.
4. **Structure** — a brief description of the main modules and functions.

Render it after editing:

```r
devtools::build_readme()
```

Add `README.Rmd` to `.Rbuildignore` so it is not included in the package bundle:

```r
usethis::use_build_ignore("README.Rmd")
```

---

## File structure after scaffolding

```
mypkg/
├── DESCRIPTION           # package metadata (edit this)
├── NAMESPACE             # auto-generated — never edit manually
├── README.Rmd            # source for README.md
├── README.md             # rendered from README.Rmd
├── R/                    # all .R source files go here
├── man/                  # auto-generated .Rd help files
├── vignettes/
│   ├── tutorial.Rmd      # learning-oriented walkthrough
│   ├── how-to.Rmd        # goal-oriented task procedures
│   ├── reference.Rmd     # technical description of all exports
│   └── explanation.Rmd   # design decisions and architecture
├── mypkg.Rproj           # RStudio project file
├── .Rbuildignore         # files excluded from package build
└── .gitignore            # standard R gitignore
```

---

## Critical rules

- **Never** edit `NAMESPACE` manually — it is always generated by `devtools::document()`.
- **Never** use `create_package('.')` — use `getwd()`.
- `DESCRIPTION` must have all 7 required fields or `devtools::check()` will error.
- `Encoding: UTF-8` must be added manually (roxygen2 requires it but won't add it automatically).
- `.Rbuildignore` patterns use regex — always use `usethis::use_build_ignore()` rather than editing by hand.

---

## Common follow-up skills

- `r-structure-shiny` — add modules, standalone app function, and `app.R`

- `r-document-pkg` — add `roxygen2` documentation

- `r-manage-deps` — declare package dependencies

- `r-logging` — add structured logging with the `logger` package

- `r-shinyelectron-pkg` — convert the app-package into a downloadable desktop installer

- `r-defensive-prog` — add `tryCatch()` error handling at system boundaries
