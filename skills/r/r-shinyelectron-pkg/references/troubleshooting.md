# Troubleshooting (R)

| Symptom | Fix |
|---|---|
| `there is no package called 'x'` during shinylive build | `pkgs <- shinyelectron::app_dependencies("electron/app"); install.packages(setdiff(pkgs, rownames(installed.packages())))` |
| Own R package missing from WASM bundle | Package not on CRAN/R-universe → publish to R-universe or switch to a native strategy |
| App opens then blank / port error | Entry point calls `shiny::runApp()`; return a `shiny.appobj` instead |
| golem `app_sys()`/`system.file()` returns "" | Package was sourced not installed; launcher must use `library(pkg)` |
| Files not found at runtime | Paths relative to CWD; use `system.file()` |
| Node/npm too old | `shinyelectron::install_nodejs()` |
| Retry after failed build | Partial output is cleaned automatically; `overwrite = TRUE` only for successful prior builds |
| Diagnose packaged app | Launch with `SHINYELECTRON_DEBUG=1`; `shinyelectron::sitrep_electron_project("electron/dist/electron-app")` |
| Deprecated `r-shinylive` app_type | Use `app_type = "r-shiny", runtime_strategy = "shinylive"` |
