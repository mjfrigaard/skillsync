---
name: py-manage-deps
description: >
  Declares, audits, and manages dependencies in a Python package or Shiny for
  Python app-package with pyproject.toml and uv: [project.dependencies],
  optional extras, or [dependency-groups]; version specifiers and markers;
  uv add, remove, lock, and sync; import style, optional imports, and
  exports; and keeping Shiny out of core logic. Use when adding an import to
  src/ code, choosing where a dependency belongs, fixing missing or unused
  dependencies, or auditing what a package depends on.
---

# py-manage-deps

## Purpose

Declare, audit, and manage the dependencies of a Python package (including a Shiny for Python app-package). Covers the three places a dependency lives (`pyproject.toml`, `uv.lock`, and `.venv/`), where each kind of dependency belongs, the uv commands that keep them in sync, import style inside the package, optional imports, and checking that what the code imports matches what the package declares. The R counterpart is `r-manage-deps`.

## Source

Primary: Posit's [py-shiny](https://github.com/posit-dev/py-shiny) repository: `pyproject.toml` (runtime dependencies, markers, extras), `AGENTS.md` (import organization), `shiny/__init__.py` (exports), and `shiny/ui/_theme.py` (`check_theme_pkg_installed()`, the optional import pattern); the [Shiny for Python install guide](https://shiny.posit.co/py/get-started/install.html).  
General practice: the [PyPA guide to writing pyproject.toml](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/), [PEP 735](https://peps.python.org/pep-0735/) (dependency groups), the [uv dependency docs](https://docs.astral.sh/uv/concepts/projects/dependencies/), the [Scientific Python Development Guide](https://learn.scientific-python.org/development/), and [deptry](https://deptry.com/).  
Further reading: Research Software Engineering with Python: https://github.com/merely-useful/py-rse (packaging chapter).

## When to use this skill

* Adding a new `import` of a third party package to `src/` code.
* Deciding between `[project.dependencies]`, an optional extra, and a dependency group.
* Choosing version bounds or environment markers.
* Fixing `ModuleNotFoundError`, a stale `uv.lock`, or packages that vanished after `uv sync`.
* Choosing between `import pkg`, `import pkg as alias`, `from pkg import name`, and relative imports.
* Making a heavy or optional package importable only when needed.
* Auditing for missing, unused, or misplaced dependencies.

## The three-level dependency system

| Level | File | Holds | Changed by |
|---|---|---|---|
| Declared | `pyproject.toml` | Ranges the package needs (`pandas>=2.2`) | `uv add`, `uv remove`, hand edits |
| Resolved | `uv.lock` | Exact versions of everything, for every platform | `uv lock` (run by `uv add`, `uv sync`, `uv run`) |
| Installed | `.venv/` | What Python imports right now | `uv sync` (run by `uv add`, `uv run`) |

Commit `pyproject.toml`, `uv.lock`, and `.python-version`; never commit `.venv/`. The code's `import` statements are a fourth level that must match the first: every third party import needs a declaration, and every declaration should be imported somewhere (see Auditing below).

## Where a dependency belongs

| Table | Published with the package? | Installed by | Use for |
|---|---|---|---|
| `[project.dependencies]` | Yes | Everyone | Packages `src/` imports at module level. The default choice. |
| `[project.optional-dependencies]` | Yes, as named extras | `pip install "pkg[extra]"`, `uv sync --extra extra` | Features users opt into: plotting, a Shiny UI on top of core logic, a cloud backend |
| `[dependency-groups]` | No | `uv sync` (`dev` by default), `uv sync --group docs` | Tools for developing the package: pytest, ruff, pyright, stubs, doc builders |
| `[build-system] requires` | No | The build frontend | The build backend only (`uv_build`, `setuptools`) |

`requires-python` sets the supported Python range; `.python-version` (from `uv python pin 3.12`) picks the version used for development.

py-shiny shows all three tables in use: `[project.dependencies]` for the runtime, extras `theme` and `otel` for optional features, and extras `dev`, `test`, and `doc` for contributor tools (installed with `pip install -e ".[dev,test,doc]"`). Listing development tools as extras predates PEP 735 and publishes them to every user. In a new uv project, put them in `[dependency-groups]`; in a project that already uses extras for them, keep its convention.

## Adding a dependency (standard workflow)

### Step 1: declare it with uv

```bash
uv add pandas                       # [project.dependencies]
uv add --optional plot matplotlib   # [project.optional-dependencies] plot
uv add --dev pytest pyright ruff    # [dependency-groups] dev
uv add --group docs quartodoc       # [dependency-groups] docs
```

Each command updates `pyproject.toml`, re-resolves `uv.lock`, and syncs `.venv/` in one step. Prefer it over hand edits; after a hand edit, run `uv sync` (or let the next `uv run` do it). Remove with the same flags: `uv remove --dev pytest`.

### Step 2: import it in `src/` code

Imports go at the top of the module, grouped standard library, third party, then local (py-shiny `AGENTS.md`); `ruff check --select I --fix` or isort keeps the order.

### Step 3: check and commit

```bash
uv lock --check                     # fails if uv.lock is stale
uv run pytest
git add pyproject.toml uv.lock
```

## Version specifiers

```toml
[project]
requires-python = ">=3.12"
dependencies = [
    "numpy>=2.0",
    "pandas>=2.2",
    "shiny>=1.2.0",
    # 1.24.0+ required: older SDKs leaked unsanitized stack traces
    "opentelemetry-api>=1.24.0",
    "uvicorn>=0.23.0;platform_system!='Emscripten'",
    "setuptools;python_version>='3.12'",
]
```

* Use lower bounds (`>=`) set to the oldest version the code works with. `uv add` writes the current version as the floor; lower it if you know older releases work.
* Explain a floor that is not obvious in a comment, as py-shiny does.
* Avoid upper caps (`<3`, `~=`) in a library: they block users from upgrading and cause resolver conflicts. Exact pins belong in `uv.lock`, never in `[project.dependencies]`. py-shiny caps only a development tool with an unstable API (`griffe>=1.3.2,<2.0.0` in its `doc` extra).
* Use environment markers after `;` for platform or Python specific dependencies. py-shiny excludes server only packages from `Emscripten` (Shinylive in the browser).

## Upgrading and reproducing

| Task | Command |
|---|---|
| Recreate the environment on a fresh clone or branch switch | `uv sync` |
| CI: install exactly the lockfile, fail if stale | `uv sync --locked` |
| Upgrade one package within its bounds | `uv lock --upgrade-package pandas` |
| Upgrade everything within bounds | `uv lock --upgrade` |
| See direct dependencies and where each comes from | `uv tree --depth 1` |
| See what is outdated | `uv tree --outdated --depth 1` |
| Write `requirements.txt` for a deployment target | `uv export --no-hashes --no-dev --format requirements-txt -o requirements.txt` |

`uv sync` is exact: it uninstalls anything not in the selected tables, including extras installed earlier. Keep extras with `uv sync --extra plot` or `uv sync --all-extras`. A package that works until the next `uv add` usually means an extra was dropped.

Posit Connect Cloud deploys from `requirements.txt`, so export one from `uv.lock` rather than writing it by hand; add `--extra app` when the app needs an extra.

## Import style

### Third party packages

* Import the module with its conventional alias and call through it: `import numpy as np`, `import pandas as pd`, `import polars as pl`, `import matplotlib.pyplot as plt`. The origin of every call stays visible.
* Use `from pkg import name` for a package's designed public API and for typing names: `from shiny import App, Inputs, Outputs, Session, reactive, render, ui` (py-shiny's own examples), `from pathlib import Path`, `from typing import Literal`.
* Never `from pkg import *`.

### The package's own modules

py-shiny imports its own modules with relative imports (`from ._app import App`, `from .._utils import wrap_async`). Use them inside the package, with one exception: a module that is also launched by file path (`shiny run src/pyap/app.py`) runs as a top level script, so a relative import there fails with `ImportError: attempted relative import with no known parent package`. Either launch it as a module (`shiny run pyap.app:app`, which works with relative imports) or use absolute imports in that file (`from pyap.utils import scatter_plot`). Never import a sibling as a top level module (`from utils import ...`): it only works by accident of the working directory.

### Type-only imports

Imports needed only in annotations go under `TYPE_CHECKING`, so they cost nothing at runtime and can name optional packages. With `from __future__ import annotations`, the annotations are never evaluated:

```python
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd
    from matplotlib.figure import Figure
```

## Optional and lazy imports

py-shiny keeps imports at the top of the file and avoids imports inside functions, with two exceptions: breaking an import cycle, and using a package from an optional extra. For an extra, check that the package exists, raise an `ImportError` that names the extra, then import inside the function (the pattern of `check_theme_pkg_installed()` in `shiny/ui/_theme.py`):

```python
"""Plotting helpers (need the ``plot`` extra)."""

from __future__ import annotations

import importlib.util
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd
    from matplotlib.figure import Figure


def check_pkg_installed(pkg: str, extra: str) -> None:
    if importlib.util.find_spec(pkg) is None:
        raise ImportError(
            f"The '{pkg}' package is required for plotting. "
            f'Install it with `uv add "pyap[{extra}]"`.'
        )


def dose_plot(data: pd.DataFrame) -> Figure:
    """Scatter plot of response by dose."""
    check_pkg_installed("matplotlib", extra="plot")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots()
    ax.scatter(data["dose"], data["response"])
    return fig
```

Do not lazily import a required dependency to speed up startup; declare it and import it at the top.

## Keeping Shiny out of core logic

Core functions (data loading, transforms, models, plots) must not import `shiny`: they stay testable without a session and reusable outside the app. Put Shiny code in its own modules (`app.py`, `modules/`) that import the core, never the other way round.

* App-package (the app is the product): `shiny` goes in `[project.dependencies]`, and the rule is enforced by module boundaries alone.
* Library with an optional app: `shiny` goes in an extra (`uv add --optional app shiny`), and only the app modules import it.

A test enforces the boundary in either case:

```python
# tests/test_imports.py
import subprocess
import sys


def test_core_modules_do_not_import_shiny() -> None:
    code = "import sys, pyap.summaries; print('shiny' in sys.modules)"
    out = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True
    )
    assert out.stdout.strip() == "False"
```

The subprocess gives the test a clean `sys.modules`, unaffected by other tests that imported Shiny.

## Exports

Python has no export file. Every name in a module is importable unless it starts with an underscore; `__init__.py` decides what is available as `pyap.<name>`, and `__all__` lists the public names for `from pyap import *` and for documentation tools. py-shiny names private modules and helpers with a leading underscore (`_app.py`, `_utils.py`), imports public objects into `shiny/__init__.py`, and lists them in `__all__`.

<!-- skill-test: file: src/pyap/__init__.py -->
```python
# src/pyap/__init__.py
"""A Shiny for Python app-package."""

from ._app import run_app
from .summaries import group_means

__all__ = ("group_means", "run_app")
```

Start small. Public names are API: adding is easy, removing is a breaking change.

## Auditing dependencies

Run [deptry](https://deptry.com/) against the source folder without adding it to the project:

```bash
uv run --with deptry deptry src
```

| Code | Meaning | Fix |
|---|---|---|
| `DEP001` | Imported but not declared | `uv add pkg` (or `--optional` if the import is guarded) |
| `DEP002` | Declared but never imported | `uv remove pkg`, or move it to a group if it is a tool |
| `DEP003` | Imported but only installed as a dependency of a dependency | Declare it directly |
| `DEP004` | A dev group package imported in `src/` | Move it to `[project.dependencies]` or stop importing it |

deptry treats extras as declared, so it does not catch Shiny leaking into core modules; the test above does. When a distribution name differs from its import name (`scikit-learn` and `sklearn`), deptry reads installed metadata to map them, so run it after `uv sync --all-extras`. Then run `uv lock --check` and `uv tree --depth 1` to confirm the lockfile and the direct dependency list.

## Common pitfalls

| Mistake | Fix |
|---|---|
| `pip install pkg` into `.venv/` | The next `uv sync` removes it; use `uv add` |
| Package disappears after `uv add` or `uv sync` | It came from an extra; sync with `--extra name` or `--all-extras` |
| Exact pins (`pandas==2.2.3`) in `[project.dependencies]` | Use a lower bound; the lockfile holds exact versions |
| pytest, ruff, or pyright in `[project.dependencies]` | Move them to `[dependency-groups] dev` (`uv add --dev`) |
| Importing a package that is only installed transitively | Declare it directly (deptry `DEP003`) |
| `import shiny` in a core module | Move the Shiny code into the app layer; add the import test |
| Relative import in a file launched by path | Launch it as `pkg.module:app`, or use absolute imports in that file |
| Editing `pyproject.toml` by hand while an activated `.venv/` is in use | Run `uv sync`; an activated environment does not sync itself |
| A hand written `requirements.txt` | Generate it with `uv export` |

## Full example: adding pandas, a plot extra, and test tools

```bash
# 1. declare runtime, optional, and development dependencies
uv add pandas numpy
uv add --optional plot matplotlib
uv add --dev pytest pyright ruff pandas-stubs

# 2. write src/pyap/summaries.py (imports pandas and numpy at the top)
#    and src/pyap/plots.py (checks for matplotlib, imports it inside dose_plot())

# 3. install everything for development
uv sync --all-extras

# 4. audit and verify
uv run --with deptry deptry src
uv lock --check
uv run pytest
```

## Common follow-up skills

* `py-program`: general coding, style, and reproducibility conventions.
* `shiny-py-app-pkgs`: package layout and `pyproject.toml` basics.
* `py-structure-shiny`: separating the Shiny layer from core modules.
* `py-test-shiny`: testing modules and apps once the import boundary is set.
* `py-document-pkg`: documenting the public names listed in `__all__`.
* `py-manage-data`: package data files, which are not dependencies but ship with the package.
* `py-shinyelectron-pkg`: bundling the locked environment into a desktop app.
