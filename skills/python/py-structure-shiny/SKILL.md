---
name: py-structure-shiny
description: >
  Structures Shiny for Python (Core API) code inside a src layout package:
  @module.ui and @module.server modules with ids and namespacing, passing
  reactives between modules, Shiny free utility functions, app_ui() and
  app_server(), a create_app() factory, a run() launcher built on
  shiny.run_app("pkg.app:app"), a root app.py for Connect and shinyapps.io,
  and a [project.scripts] entry point. Use when adding UI and server code to
  a Python package, organizing modules, writing a launch function or console
  command, preparing app.py for deployment, or fixing import and launch
  errors such as ModuleNotFoundError or an app that will not reload.
---

# py-structure-shiny

## Purpose

Structure Shiny for Python code inside an installable package so the app is testable, importable, and deployable: Core API modules, a small set of top level functions (`app_ui()`, `app_server()`, `create_app()`, `run()`), a module level `app` object, a console command, and a thin `app.py` for deployment. This is the Python counterpart of `r-structure-shiny`. Always use the Core API; never Shiny Express.

The overview skill `shiny-py-app-pkgs` covers the src layout, `pyproject.toml`, `uv`, ruff, and mypy, and shows a one module example. Read it first for package setup; this skill goes deeper on app structure.

## Source

Posit (primary):

* py-shiny source: `shiny/module.py`, `shiny/_app.py`, `shiny/_main/_run.py` (`run_app()`, `factory=`), https://github.com/posit-dev/py-shiny
* py-shiny bundled skill references: `shiny/.agents/skills/shiny-for-python/references/modules-core.md`
* Shiny for Python docs: https://shiny.posit.co/py/docs/modules.html, https://shiny.posit.co/py/docs/deploy.html

General practice: Research Software Engineering with Python: https://github.com/merely-useful/py-rse.

## When to use this skill

* Adding Shiny UI and server code to a Python package.
* Splitting a long `app.py` into modules, or deciding what goes in a module.
* Passing reactive values into or out of a module.
* Writing a launch function, a console command, or `python -m pkg` support.
* Making a root `app.py` that deploys to Posit Connect or shinyapps.io.
* Fixing `ModuleNotFoundError`, an app that will not reload, an attribute not found error, or blank module outputs.

---

## Package layout

```
pyap/
├── app.py                  # deployment entry point (imports pkg.app:app)
├── pyproject.toml
├── src/
│   └── pyap/
│       ├── __init__.py
│       ├── __main__.py     # python -m pyap
│       ├── app.py          # app_ui, app_server, create_app, app, run
│       ├── data.py         # data loading (importlib.resources)
│       ├── data/movies.csv
│       ├── mod_movies.py   # section module (layout)
│       ├── mod_vars.py     # input module
│       ├── mod_scatter.py  # output module
│       └── utils.py        # plain Python, no shiny import
└── tests/
```

One module per file, named `mod_<name>.py`, holding `<name>_ui()` and `<name>_server()`. Utility code lives in files that never import `shiny`.

## Module hierarchy

Mirror the R app-package pattern: a section module owns the layout, input modules collect inputs and return reactives, output modules render, and utility functions do the work.

```
█─create_app
├─█─app_ui
│ └─█─movies_ui            # section: layout_sidebar(), sidebar()
│   ├─█─vars_ui            # inputs
│   └─█─scatter_ui         # outputs
└─█─app_server
  └─█─movies_server
    ├─█─vars_server        # returns a reactive.calc
    └─█─scatter_server     # @render.plot
      └─scatter_plot       # utility function
```

Generate this tree from the code with `py-fun-call-stack` (`call_tree_dir("src/pyap", root="create_app")`).

---

## Step 1: Utility functions (Shiny free)

<!-- skill-test: file: src/pyap/utils.py -->

```python
# src/pyap/utils.py
"""Plotting helpers. No shiny imports in this module."""

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.figure import Figure


def scatter_plot(
    df: pd.DataFrame,
    x_var: str,
    y_var: str,
    col_var: str,
    alpha_var: float = 0.5,
    size_var: int = 3,
    title: str = "",
) -> Figure:
    """Scatter plot of df colored by a categorical column."""
    missing = {x_var, y_var, col_var} - set(df.columns)
    if missing:
        raise KeyError(f"columns not in df: {sorted(missing)}")
    fig, ax = plt.subplots()
    for cat, subset in df.groupby(col_var):
        ax.scatter(subset[x_var], subset[y_var], alpha=alpha_var,
                   s=size_var**2 * 10, label=str(cat))
    ax.set_xlabel(x_var)
    ax.set_ylabel(y_var)
    if title:
        ax.set_title(title)
    ax.legend(title=col_var)
    return fig
```

Utilities take plain values (strings, numbers, DataFrames), never `input` or `session`. That keeps them testable with plain pytest.

## Step 2: Input module (returns a reactive)

<!-- skill-test: file: src/pyap/mod_vars.py -->

```python
# src/pyap/mod_vars.py
from shiny import Inputs, Outputs, Session, module, reactive, ui

NUMERIC = ["critics_score", "audience_score", "imdb_rating", "runtime"]
CATEGORICAL = ["mpaa_rating", "genre"]


@module.ui
def vars_ui() -> ui.TagList:
    return ui.TagList(
        ui.input_select("x", "X-axis:", NUMERIC, selected="critics_score"),
        ui.input_select("y", "Y-axis:", NUMERIC, selected="audience_score"),
        ui.input_select("z", "Color by:", CATEGORICAL),
        ui.input_slider("alpha", "Alpha:", min=0, max=1, value=0.5),
        ui.input_slider("size", "Size:", min=1, max=5, value=3),
    )


@module.server
def vars_server(input: Inputs, output: Outputs, session: Session) -> reactive.Calc_[dict]:
    @reactive.calc
    def selected() -> dict:
        return {"x": input.x(), "y": input.y(), "z": input.z(),
                "alpha": input.alpha(), "size": input.size()}

    return selected
```

How the decorators work (from `shiny/module.py`):

* `@module.ui` injects a leading `id` argument. Do not declare `id` yourself; call it as `vars_ui("vars")`.
* `@module.server` is written with `input, output, session` first, then extra arguments, but called as `vars_server("vars", ...)`.
* Inside a module, use bare ids (`"x"`, `input.x()`); Shiny prefixes them (`vars-x`). Never build `"vars_x"` by hand.
* The same id string in `<name>_ui(id)` and `<name>_server(id)` links the two halves.

## Step 3: Output module (receives reactives)

<!-- skill-test: file: src/pyap/mod_scatter.py -->

```python
# src/pyap/mod_scatter.py
from typing import Callable

import pandas as pd
from shiny import Inputs, Outputs, Session, module, render, ui

from pyap.utils import scatter_plot


@module.ui
def scatter_ui() -> ui.Tag:
    return ui.card(ui.output_plot("plot"))


@module.server
def scatter_server(
    input: Inputs, output: Outputs, session: Session,
    data: pd.DataFrame, vals: Callable[[], dict],
) -> None:
    @render.plot
    def plot():
        v = vals()
        return scatter_plot(data, v["x"], v["y"], v["z"], v["alpha"], v["size"])
```

Passing values between modules:

* Pass the reactive object itself (`vals=selected`), not its value (`vals=selected()`). Call it inside the render function so the dependency is tracked.
* Type it as `Callable[[], T]`; any `reactive.calc`, `reactive.value`, or plain function fits, which makes the module easy to test.
* Static data (read once at startup) can be passed as a plain DataFrame.
* Return values from a server function instead of reading another module's inputs from the parent.

## Step 4: Section module (layout)

<!-- skill-test: file: src/pyap/mod_movies.py -->

```python
# src/pyap/mod_movies.py
import pandas as pd
from shiny import Inputs, Outputs, Session, module, ui

from pyap.mod_scatter import scatter_server, scatter_ui
from pyap.mod_vars import vars_server, vars_ui


@module.ui
def movies_ui() -> ui.Tag:
    return ui.layout_sidebar(
        ui.sidebar(vars_ui("vars")),
        scatter_ui("scatter"),
    )


@module.server
def movies_server(input: Inputs, output: Outputs, session: Session,
                  data: pd.DataFrame) -> None:
    vals = vars_server("vars")
    scatter_server("scatter", data=data, vals=vals)
```

Nested ids compose automatically: the plot id in the browser is `movies-scatter-plot`. Tests and Playwright controllers use these full ids.

## Step 5: app_ui, app_server, create_app, run

<!-- skill-test: file: src/pyap/app.py -->

```python
# src/pyap/app.py
"""App UI, server, factory, and launcher."""

import shiny
from shiny import App, Inputs, Outputs, Session, ui

from pyap.data import load_movies
from pyap.mod_movies import movies_server, movies_ui

movies = load_movies()


def app_ui() -> ui.Tag:
    return ui.page_fillable(ui.h2("Movies"), movies_ui("movies"))


def app_server(input: Inputs, output: Outputs, session: Session) -> None:
    movies_server("movies", data=movies)


def create_app() -> App:
    return App(app_ui(), app_server)


app = create_app()


def run() -> None:
    """Launch the app in a browser."""
    shiny.run_app("pyap.app:app", launch_browser=True)
```

Rules:

* `app` must exist at module level: `shiny run`, `run_app()`, Connect, and test fixtures all look up an attribute named `app`.
* `create_app()` is the factory tests call (`test_server(create_app())`); it also works with `shiny run --factory pyap.app:create_app`.
* `run()` passes an import string, not the `App` object. `run_app(app, reload=True)` cannot reload and prints "You must pass the application as an import string to enable 'reload'".
* `import shiny` and call `shiny.run_app()`. If you name your own launcher `run_app()`, a `from shiny import run_app` would be shadowed.
* `run_app()` accepts `host`, `port` (0 for random), `reload`, and `launch_browser`; pass them through `run()` if users need them.
* Read package data with `importlib.resources.files("pyap")`, not a relative path, so the app works from any folder (see `py-manage-data`).

## Step 6: Entry points

```toml
# pyproject.toml
[project.scripts]
pyap = "pyap.app:run"
```

<!-- skill-test: file: src/pyap/__main__.py -->

```python
# src/pyap/__main__.py
from pyap.app import run

run()
```

Run `uv sync` after editing `[project.scripts]`, then any of these launch the app:

```bash
uv run pyap                                   # console script
uv run python -m pyap                         # __main__.py
uv run shiny run --reload pyap.app:app        # module string, any folder
uv run shiny run --reload src/pyap/app.py     # file path, during development
```

## Step 7: Root app.py for deployment

Connect and shinyapps.io look for a file named `app.py` with an `app` object. Keep it one line:

<!-- skill-test: file: app.py -->

```python
# app.py (project root)
"""Deployment entry point."""

from pyap.app import app  # noqa: F401
```

The deployment server must be able to import `pyap`, so the package has to be installed there. Generate `requirements.txt` from the lock file; it lists the project itself as `-e .`, so the bundle must include `pyproject.toml` and `src/`:

```bash
uv export --format requirements-txt --no-hashes -o requirements.txt
```

The same root `app.py` is the target for end-to-end tests (`create_app_fixture("../app.py")`, see `py-test-shiny`).

---

## Common import and launch errors

| Symptom | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'utils'` | `from utils import ...` works with `shiny run src/pyap/app.py` but not when imported as `pyap.app` | Use package imports: `from pyap.utils import ...` |
| `ModuleNotFoundError: No module named 'pyap'` | Package not installed in the environment | `uv sync` (editable install) and run through `uv run` |
| `pyap: command not found` | `[project.scripts]` edited but not synced | `uv sync` |
| `Attribute "app" not found in module` | App object named something else, or created only inside a function | Keep `app = create_app()` at module level, or use `--factory` |
| Reload does nothing, warning about import string | `run_app(app_object, reload=True)` | Pass `"pyap.app:app"` |
| `FileNotFoundError: movies.csv` | Relative path resolved from the launch folder | `importlib.resources.files("pyap")` |
| Module outputs stay blank | Different ids in `<name>_ui()` and `<name>_server()`, or the server was never called | Same id in both; call every module server from its parent server |
| `TypeError: f() missing 1 required positional argument: 'id'` | `id` declared in a `@module.ui` function | Remove it; the decorator injects it |
| App treated as Express | The launched `app.py` imports `shiny.express` | Use `from shiny import App, ui, ...` only |

## Critical rules

* Core API only. No `shiny.express` imports anywhere in the package.
* Utility modules never import `shiny`; modules pass plain values into them.
* Use bare ids inside modules; never hand prefix or concatenate namespaces.
* Pass reactives by object, call them inside reactive contexts.
* Keep `app` at module level in `src/<pkg>/app.py`, and launch it by import string.
* Absolute package imports (`from pyap.x import y`) everywhere inside `src/`.
* The root `app.py` only imports; no app logic lives there.

## Common follow-up skills

* `shiny-py-app-pkgs`: src layout, `pyproject.toml`, `uv`, ruff, mypy.
* `py-test-shiny`: tests for utilities, module servers with `test_server()`, and Playwright.
* `py-fun-call-stack`: print the `create_app()` call tree for docs.
* `py-manage-deps`: declare `shiny`, `pandas`, `matplotlib` and dev groups.
* `py-manage-data`: ship and read data files with `importlib.resources`.
* `py-document-pkg`: docstrings for modules and the launcher.
* `py-defensive-prog`: `req()`, validation, and error handling in modules.
* `py-logging`: logging in modules and the launcher.
* `py-program`: general Python conventions.
* `py-shinyelectron-pkg`: turn the package into a desktop installer.
