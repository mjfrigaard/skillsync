# Runtime strategies (R)

| Strategy | Ships | End user needs | Pick when |
|---|---|---|---|
| shinylive (default) | Electron + WASM bundle | nothing | deps run in webR |
| bundled | Electron + portable R | nothing | offline, native deps (150 to 300 MB) |
| auto-download | Electron + downloader | internet on first launch | public distribution, smaller installer |
| system | Electron only | R on PATH | internal tools for R users |
| container | Electron + container config | Docker or Podman | heavy system deps, exact reproducibility |

Decision tree: deps run in webR? → shinylive. Else users have R? → system.
Else complex system deps? → container. Else internet on first launch? → auto-download, else bundled.

Constraints
- Linux: portable R exists only for macOS/Windows → shinylive, system or container.
- macOS artifacts build only on macOS. bundled cannot cross-build.
- `r.version` pins affect bundled, auto-download, container only.
- Container: R system libs auto-detected via Posit Package Manager.

shinylive checks
- `shinyelectron::app_dependencies("electron/app")`, then confirm each is available at
  https://repo.r-wasm.org or an R-universe. Anything with compiled code needs a webR build.

## Multi-app suites

One package exposing several apps → one launcher dir per app under `electron/apps/<id>/`
and a suite config at `electron/`:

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
shinylive and container apps choose freely. All native R apps (bundled/system/auto-download)
must share one strategy.
