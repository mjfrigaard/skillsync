---
name: r-shinyelectron-pkg
description: >
  Converts a Shiny app built as an R package (DESCRIPTION plus launch_app()
  or run_app()) into a desktop installer (.dmg, .exe, .AppImage) with
  shinyelectron, including signing, notarizing, and CI builds. Use when
  turning a Shiny app-package into a desktop or offline app, or building
  Electron installers for several operating systems.
---

# r-shinyelectron-pkg

## Purpose

Convert a Shiny app structured as an R package (DESCRIPTION, `launch_app()`/`run_app()`) into a downloadable desktop installer (.dmg/.app, .exe, .AppImage) using the shinyelectron R package (>= 0.2.1).

## Source

Package: shinyelectron (https://r-pkg.thecoatlessprofessor.com/shinyelectron/)   
Supporting files: `<this skill folder>/` (`references/`, `scripts/`, `assets/`)   

---

## When to use this skill

- User wants to turn a Shiny app-package into a desktop app
- User wants to ship a Shiny app offline or build an Electron installer
- User needs to sign/notarize a desktop build
- User wants a CI workflow that builds installers for multiple operating systems

---

## Overview

shinyelectron only understands an *app directory* (`app.R` or `ui.R`+`server.R`).
A package is not an app directory, so the job is: **generate a thin launcher app dir that
imports the package, configure dependencies so the package is installable at build time,
then call `shinyelectron::export()`**. Never restructure the user's package to fit.

## Workflow

Copy this checklist and tick it off:

```
- [ ] 1. Find the entry point
- [ ] 2. Preflight the build machine
- [ ] 3. Pick runtime strategy
- [ ] 4. Scaffold electron/ launcher (script)
- [ ] 5. Make the package installable for the chosen strategy
- [ ] 6. app_check(), then export() with run_after = TRUE
- [ ] 7. (optional) signing + CI workflow
```

### 1. Find the entry point

- `DESCRIPTION` at root. Find the exported launcher (`launch_app()` with `--entry=launch_app`, `run_app()` for golem/leprechaun,
  otherwise any exported fn returning `shiny::shinyApp()`). It **must return a
  `shiny.appobj`**, not call `shiny::runApp()`; shinyelectron owns the port and process.
  If it calls `runApp()`, propose adding an exported `app_object()` that returns the appobj
  and have `run_app()` wrap it (non-breaking).
- Read name/version/title from DESCRIPTION so the installer matches the package.

### 2. Preflight

```r
shinyelectron::sitrep_shinyelectron()   # Node >= 22, npm >= 11.5, R >= 4.4, build tools
shinyelectron::install_nodejs()         # if Node missing; no admin rights needed
```

### 3. Pick the runtime strategy

Walk the tree in [references/strategies.md](references/strategies.md). Short form:
all deps run in webR → `shinylive`; users have R → `system`;
heavy system libs (sf, GDAL, DB drivers) → `container`; online first run OK → `auto-download`;
else `bundled`. **A Linux target excludes `bundled` and `auto-download`.**
macOS installers only build on macOS; `bundled` cannot cross-build → use CI matrix.

### 4. Scaffold

Run from the package root. Idempotent; never touches source files beyond ignore lists.

```bash
Rscript <this skill folder>/scripts/scaffold_r.R --strategy=shinylive [--entry=run_app] [--repo=https://ORG.r-universe.dev]
```

It creates:

```
electron/
├── app/
│   ├── app.R                 # one-line launcher importing the package
│   └── _shinyelectron.yml    # name/version from package metadata, strategy, deps
└── build.R                   # app_check() + export() into electron/dist
```
and adds `electron/` to `.Rbuildignore` and `electron/dist/` to `.gitignore`.

### 5. Make the package installable (the part that usually fails)

The launcher does `library(<pkg>)` so auto-detection finds it.
- `shinylive`: `shinylive::export()` compiles from *installed* packages and needs a
  **WebAssembly binary** of the user's package. CRAN packages and packages installed from
  an **R-universe** get one automatically. A purely local package does not. Recommend
  publishing to R-universe (free, builds wasm binaries on every push), install it from there
  on the build machine, and run `shinyelectron::app_dependencies("electron/app")` to install
  the rest. If the package cannot be published, switch strategy.
- `bundled` / `auto-download` / `system`: packages are installed from `dependencies.r.repos`.
  Put the package's repo first (R-universe, internal Posit Package Manager, or a
  local CRAN-like repo built with `tools::write_PACKAGES()` and referenced as `file://`),
  followed by CRAN. List the package in `dependencies.r.packages`.
  Verify the local `file://` route with a real build before relying on it.
- Anything loaded dynamically goes in `dependencies.extra_packages`.
- Resource files: use `system.file()` from the installed package, never the CWD.

### 6. Validate and build

```r
source("electron/build.R")   # app_check() then export(..., run_after = TRUE)
```
Ship only `electron/dist/electron-app/dist/`. Launch with `SHINYELECTRON_DEBUG=1` to see runtime
detection, dependency installs, and server startup when a packaged app misbehaves.
Common failures and fixes: [references/troubleshooting.md](references/troubleshooting.md).

### 7. Signing and CI

- `sign = TRUE` uses `CSC_LINK`, `CSC_KEY_PASSWORD`, `APPLE_ID`,
  `APPLE_APP_SPECIFIC_PASSWORD`, `APPLE_TEAM_ID`. Never write secrets into files.
- For multi-OS installers copy [assets/build-installers.yml](assets/build-installers.yml)
  to `.github/workflows/`. Secrets go in **job-level `env:`**, not the step's `with:`.
  The workflow installs the package from the checkout before building.

## Rules

- Keep package source untouched except for minimal, non-breaking entry-point fixes you
  propose and the user approves.
- Pin the app `version` to the package version; bump the package, not the YAML.
- Prefer `_shinyelectron.yml` over long `export()` calls; function args override the file.
- Several apps in one package (e.g. `run_admin()`, `run_viewer()`) → multi-app suite, see
  [references/strategies.md](references/strategies.md#multi-app-suites).

---

## Common follow-up skills

- `r-structure-shiny` — `launch_app()` must return a `shiny.appobj` for the launcher
- `r-manage-deps` — DESCRIPTION dependencies that the build installs
- `r-manage-resources` — `system.file()` paths that must resolve in the packaged app
- `py-shinyelectron-pkg` — the same workflow for Shiny for Python packages
- `shell-style` — any shell scripts or multi-line CI steps the build needs
