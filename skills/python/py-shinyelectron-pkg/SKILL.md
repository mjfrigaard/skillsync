---
name: py-shinyelectron-pkg
description: >
  Converts a Shiny for Python app packaged with pyproject.toml and a src
  layout into a desktop installer (.dmg, .exe, .AppImage) with the
  shinyelectron R package, including signing, notarizing, and CI builds. Use
  when turning a Shiny for Python package into a desktop or offline app, or
  building Electron installers for several operating systems.
---

# py-shinyelectron-pkg

## Purpose

Convert a Shiny for Python app structured as a Python package (`pyproject.toml`, `src` layout, module-level `shiny.App` object) into a downloadable desktop installer (.dmg/.app, .exe, .AppImage) using the shinyelectron R package (>= 0.2.1).

## Source

Mirrors: `r-shinyelectron-pkg`   
Package: shinyelectron (https://r-pkg.thecoatlessprofessor.com/shinyelectron/)   
Supporting files: `<this skill folder>/` (`references/`, `scripts/`, `assets/`)   

---

## When to use this skill

- User wants to turn a Shiny for Python package into a desktop app
- User wants to ship a Shiny for Python app offline or build an Electron installer
- User needs to sign/notarize a desktop build
- User wants a CI workflow that builds installers for multiple operating systems

---

## Overview

shinyelectron only understands an *app directory* (`app.py`). A package is not an app
directory, so the job is: **generate a thin launcher app dir that imports the package,
vendor the package next to it so it imports under every strategy, then call
`shinyelectron::export()`**. Never restructure the user's package to fit.

shinyelectron is an R package, so the **build machine** needs R (>= 4.4) and Node.
End users need neither unless the `system` strategy is chosen.

## Workflow

Copy this checklist and tick it off:

```
- [ ] 1. Find the App object
- [ ] 2. Preflight the build machine
- [ ] 3. Pick runtime strategy
- [ ] 4. Scaffold electron/ launcher (script)
- [ ] 5. Check dependencies for the chosen strategy
- [ ] 6. app_check(), then export() with run_after = TRUE
- [ ] 7. (optional) signing + CI workflow
```

### 1. Find the App object

- `pyproject.toml` at root with a `src/<pkg>/` (or `<pkg>/`) directory.
- Find the module-level `shiny.App` instance, commonly `src/<pkg>/app.py: app = App(app_ui, server)`.
- If the app is built inside a function (e.g. `create_app()`), or lives in a root-level
  `app.py` outside the package, propose adding `src/<pkg>/app.py` with a module-level
  `app = App(...)` (non-breaking).
- Shiny Core only. Shiny Express apps have no `App` object to import.
- Name/version come from `[project]`. A `dynamic` version must be set in `_shinyelectron.yml` by hand.

### 2. Preflight

```bash
uv pip install shiny shinylive          # or pip install
```
```r
shinyelectron::sitrep_shinyelectron()   # Node >= 22, npm >= 11.5, R >= 4.4, build tools
shinyelectron::install_nodejs()         # if Node missing; no admin rights needed
```

### 3. Pick the runtime strategy

Walk the tree in [references/strategies.md](references/strategies.md). Short form:
all deps pure Python or in Pyodide → `shinylive`; users have Python → `system`;
heavy system libs (GDAL, DB drivers) → `container`; online first run OK → `auto-download`;
else `bundled`. Python standalone builds cover macOS, Windows and Linux.
macOS installers only build on macOS; `bundled` cannot cross-build → use CI matrix.

### 4. Scaffold

Run from the package root. Idempotent; re-run before every build to refresh the vendored copy.

```bash
python <this skill folder>/scripts/scaffold_py.py --strategy=bundled [--module=mypkg.app] [--attr=app] [--extras=shiny]
```

It creates:

```
electron/
├── app/
│   ├── app.py                # one-line launcher: from <module> import app
│   ├── requirements.txt      # [project].dependencies (+ --extras) plus shiny
│   ├── <pkg>/                # vendored copy, regenerated each build (gitignored)
│   └── _shinyelectron.yml    # name/version from pyproject.toml, strategy, deps
└── build.R                   # app_check() + export() into electron/dist
```

Exclude `electron/` from the sdist (e.g. `[tool.hatch.build] exclude = ["electron"]`).
Pass `--extras=shiny` when Shiny and its helpers live in `[project.optional-dependencies]`.

### 5. Check dependencies

- `shinylive`: every requirement must be a pure Python wheel or shipped by Pyodide.
  Compiled extensions of the user's own package will not work → use a native strategy.
- Resource files: use `importlib.resources` or `Path(__file__).parent`, never the CWD.
- Private indexes: `dependencies.python.index_urls`.
- Container: list apt packages in `dependencies.system_packages`.

### 6. Validate and build

```bash
Rscript electron/build.R      # app_check() then export(...)
```
or `source("electron/build.R")` from an interactive R session to launch the app after the build.
Ship only `electron/dist/electron-app/dist/`. Launch with `SHINYELECTRON_DEBUG=1` to see runtime
detection, dependency installs, and server startup when a packaged app misbehaves.
Common failures and fixes: [references/troubleshooting.md](references/troubleshooting.md).

### 7. Signing and CI

- `sign = TRUE` uses `CSC_LINK`, `CSC_KEY_PASSWORD`, `APPLE_ID`,
  `APPLE_APP_SPECIFIC_PASSWORD`, `APPLE_TEAM_ID`. Never write secrets into files.
- For multi-OS installers copy [assets/build-installers.yml](assets/build-installers.yml)
  to `.github/workflows/`, and copy `scaffold_py.py` to the repo's `tools/` folder (the workflow calls it there).
  Secrets go in **job-level `env:`**, not the step's `with:`.

## Rules

- Keep package source untouched except for minimal, non-breaking entry-point fixes you
  propose and the user approves.
- Pin the app `version` to the package version; bump `pyproject.toml`, not the YAML.
- Prefer `_shinyelectron.yml` over long `export()` calls; function args override the file.
- Several apps in one package → multi-app suite, see
  [references/strategies.md](references/strategies.md#multi-app-suites).

---

## Common follow-up skills

- `shiny-py-app-pkgs` — `src` layout, `pyproject.toml`, and module-level `App` objects
- `r-shinyelectron-pkg` — the same workflow for R app-packages
- `shell-style` — any shell scripts or multi-line CI steps the build needs
