# Troubleshooting (Python)

| Symptom | Fix |
|---|---|
| `ModuleNotFoundError: <pkg>` | Re-run scaffold_py.py (vendored copy stale or missing) |
| `ImportError: cannot import name 'app'` | No module-level `app = App(...)`; expose one or pass `--attr` |
| Import works locally, fails in Pyodide | Compiled dependency; use bundled/auto-download |
| Missing optional dependency at runtime | Re-run scaffold with `--extras=<group>` |
| App opens then blank / port error | Launcher must import the `App` object, not call `app.run()` or `shiny run` |
| Files not found at runtime | Paths relative to CWD; use `importlib.resources` or `Path(__file__).parent` |
| Wrong version in installer | Dynamic version; set `app.version` in `_shinyelectron.yml` |
| Node/npm too old | `shinyelectron::install_nodejs()` |
| Retry after failed build | Partial output is cleaned automatically; `overwrite = TRUE` only for successful prior builds |
| Diagnose packaged app | Launch with `SHINYELECTRON_DEBUG=1`; `shinyelectron::sitrep_electron_project("electron/dist/electron-app")` |
| Installer named `app-1.0.0-...` | No `app.slug`; shinyelectron falls back to the folder name. `scaffold_py.py` now writes a slug from `[project].name` |
| `target="_blank"` link opens inside the app | shinyelectron 0.2.1 sets no window open handler, so the page loads in a new Electron window (needs internet). Accept it or drop `target="_blank"` |
| Download opens a Save dialog | Electron's default for `<a download>`; files are not saved silently |
