# Runtime strategies (Python)

| Strategy | Ships | End user needs | Pick when |
|---|---|---|---|
| shinylive (default) | Electron + Pyodide bundle | nothing | deps are pure Python or in Pyodide |
| bundled | Electron + portable Python | nothing | offline, compiled deps (150 to 300 MB) |
| auto-download | Electron + downloader | internet on first launch | public distribution, smaller installer |
| system | Electron only | Python on PATH | internal tools for Python users |
| container | Electron + container config | Docker or Podman | heavy system deps, exact reproducibility |

Decision tree: deps pure Python or in Pyodide? → shinylive. Else users have Python? → system.
Else complex system deps? → container. Else internet on first launch? → auto-download, else bundled.

Constraints
- Python standalone builds cover macOS, Windows and Linux.
- macOS artifacts build only on macOS. bundled cannot cross-build.
- `python.version` pins affect bundled, auto-download, container only; must satisfy `requires-python`.
- Container: list apt names in `dependencies.system_packages`.

shinylive checks
- Each line of `electron/app/requirements.txt` must be a pure Python wheel (`py3-none-any`)
  or in the Pyodide distribution.
- No `.so`/`.pyd`/`.pyx` in the package (the scaffold refuses shinylive if found).

## Multi-app suites

One package exposing several `App` objects → one launcher dir per app under
`electron/apps/<id>/` and a suite config at `electron/`:

```yaml
app: { name: "My Suite", version: "1.2.0" }
apps:
  - id: viewer
    name: "Viewer"
    path: "apps/viewer"
    runtime_strategy: "shinylive"
  - id: modeler
    name: "Modeler"
    path: "apps/modeler"
    runtime_strategy: "bundled"
```
shinylive and container apps choose freely. All native Python apps (bundled/system/auto-download)
must share one strategy.
