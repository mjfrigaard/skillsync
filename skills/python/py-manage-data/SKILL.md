---
name: py-manage-data
description: >
  Stores, ships, reads, and documents data files and static resources in a
  Shiny for Python app-package: package data in src/<pkg>/data/, preparation
  scripts in data-raw/, user supplied data, wheel inclusion with uv_build,
  hatchling, or setuptools, reading with importlib.resources.files(), parquet
  and csv with caching, and serving www/ CSS, JavaScript, and images through
  App(static_assets=...) and ui.include_css(). Use when bundling a dataset or
  asset, deciding where a file goes, shipping several app variants, or fixing
  FileNotFoundError or 404 errors after install.
---

# py-manage-data

## Purpose

Put every non-Python file in a Shiny for Python app-package where it will be installed, find it from any working directory, and serve it to the browser. Covers the three data locations (package data, preparation scripts, user data), how each build backend decides what goes in the wheel, reading files with `importlib.resources`, file formats and caching, documenting datasets, static resources for Shiny (`www/`, `static_assets`, `ui.include_css()`, `ui.include_js()`, `ui.tags`), multiple app variants, and fixing file-not-found errors. It merges the R skills `r-manage-data` and `r-manage-resources`; Python has no `inst/` or `system.file()`, because package data sits next to the code inside `src/<pkg>/`. Package layout basics live in `shiny-py-app-pkgs`.

## Source

Posit (primary):

* py-shiny `shiny/_app.py`: the `static_assets` argument of `App` (absolute paths only; a string or `Path` mounts at `/`, a dict maps mount points to paths).
* py-shiny `shiny/ui/_include_helpers.py`: `include_css()` and `include_js()` with `method="link"`, `"link_files"`, `"inline"`.
* py-shiny `pyproject.toml` and `MANIFEST.in`: setuptools `package-data` globs for `shiny/www/` and templates, `exclude-package-data` for docs only folders.
* py-shiny `shiny/pytest/_generate/_main.py`: `importlib.resources.files()` to read bundled templates.
* Repo: https://github.com/posit-dev/py-shiny

Python practice:

* `importlib.resources`: https://docs.python.org/3/library/importlib.resources.html
* PyPA, data files in packages: https://setuptools.pypa.io/en/latest/userguide/datafiles.html
* uv build backend: https://docs.astral.sh/uv/concepts/build-backend/ ; hatch build config: https://hatch.pypa.io/latest/config/build/

Data reading and formats: Python for Data Analysis: https://github.com/wesm/pydata-book; Python Polars: The Definitive Guide: https://github.com/jeroenjanssens/python-polars-the-definitive-guide.

## When to use this skill

* Bundling a `.csv`, `.parquet`, `.json`, or other file with the package.
* Deciding between package data, `data-raw/`, and data the user supplies.
* Adding CSS, JavaScript, images, or HTML to a Shiny app inside a package.
* The app works from the project root but fails elsewhere with `FileNotFoundError`.
* A file is missing from the built wheel, or the browser gets a 404 for a CSS or image file.
* Shipping more than one version of the app from one package.

## Where files go

```
pyap/
├── data-raw/                 # not installed
│   ├── movies_raw.csv
│   └── movies.py             # preparation script
├── src/
│   └── pyap/
│       ├── __init__.py
│       ├── datasets.py       # load_movies()
│       ├── app.py
│       ├── data/             # package data, installed
│       │   └── movies.parquet
│       └── www/              # static resources, installed
│           ├── style.css
│           └── logo.png
├── tests/
└── pyproject.toml
```

| Location | Holds | In the wheel? | Read with |
|---|---|---|---|
| `src/<pkg>/data/` | Clean, small datasets the app needs | Yes | `importlib.resources.files()` |
| `src/<pkg>/www/` | CSS, JS, images served to the browser | Yes | `Path(__file__).parent / "www"` passed to `App` |
| `data-raw/` | Raw inputs and the scripts that clean them | No | The scripts only |
| Outside the package | Large, private, or user data | No | A path argument or environment variable |

Decision rules:

* The app cannot start without it and it is small (a few MB): `src/<pkg>/data/`.
* It is raw, large, licensed, or private: keep it out of the package; read it from a path the caller passes.
* The browser requests it: `src/<pkg>/www/`.
* Never put a `data.py` module next to a `data/` folder; Python then imports the module and the folder name is confusing. Call the loader module `datasets.py`.

## `data-raw/`: preparation scripts

The script turns the raw file into the shipped file, so the shipped file can always be rebuilt.

```python
# data-raw/movies.py
"""Prepare the movies dataset shipped in src/pyap/data/.

Run from the project root with ``uv run python data-raw/movies.py``.
"""

from pathlib import Path

import pandas as pd

RAW = Path("data-raw/movies_raw.csv")
OUT = Path("src/pyap/data")

movies = (
    pd.read_csv(RAW)
    .dropna(subset=["audience_score"])
    .astype({"year": "int64"})
)

OUT.mkdir(parents=True, exist_ok=True)
movies.to_parquet(OUT / "movies.parquet", index=False)
```

Rules:

* Commit the script; commit the raw file only if it is small and may be shared.
* The script is the only place a relative path is acceptable, and only because it runs from the project root.
* Exclude `data-raw/**` from ruff's `D` rules if it fails docstring checks.
* `uv_build` and hatchling leave `data-raw/` out of the wheel because it is outside `src/<pkg>/`.

## Getting files into the wheel

Each backend has different defaults. Build and look, every time a data file is added:

```bash
uv build --wheel
unzip -l dist/*.whl | grep -E "data/|www/"
```

### uv_build (default for `uv init --package`)

Includes every file under `src/<pkg>/`, and does not drop files listed in `.gitignore`. No configuration needed.

```toml
[build-system]
requires = ["uv_build>=0.12.23,<0.13.0"]
build-backend = "uv_build"
```

### hatchling

Includes the files under the package folder but skips anything matched by `.gitignore`. A generated file that is ignored in git needs `force-include`:

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/pyap"]

[tool.hatch.build.targets.wheel.force-include]
"src/pyap/data/movies.parquet" = "pyap/data/movies.parquet"
```

### setuptools (what py-shiny uses)

Without `package-data` (and outside a git checkout with a VCS plugin), the wheel holds no data files at all. Declare them:

```toml
[build-system]
requires = ["setuptools>=77"]
build-backend = "setuptools.build_meta"

[tool.setuptools.packages.find]
where = ["src"]

[tool.setuptools.package-data]
pyap = ["data/*", "www/**/*"]
```

py-shiny also sets `include-package-data = false` and lists `exclude-package-data` globs for folders only the docs need. `MANIFEST.in` controls the sdist, not the wheel.

## Reading package data

Use `importlib.resources.files()` with the package name. It finds the file wherever the package is installed and never depends on the working directory.

<!-- skill-test: file: src/pyap/datasets.py -->
```python
"""Datasets shipped with pyap."""

from functools import cache
from importlib.resources import files

import pandas as pd

__all__ = ["load_movies"]


@cache
def load_movies() -> pd.DataFrame:
    """Load the movies dataset shipped with the package."""
    path = files("pyap").joinpath("data", "movies.parquet")
    with path.open("rb") as f:
        return pd.read_parquet(f)
```

Rules:

* `joinpath()` with several parts needs Python 3.11 or later; on 3.10 write `files("pyap") / "data" / "movies.parquet"`.
* `files()` returns a `Traversable`. Open it with `.open()` or `.read_bytes()`. A library that insists on a real file path gets one from `importlib.resources.as_file()`:

  ```python
  from importlib.resources import as_file, files

  import pandas as pd

  with as_file(files("pyap").joinpath("data", "movies.csv")) as p:
      df = pd.read_csv(p)
  ```

* Never `pd.read_csv("movies.csv")` or `open("src/pyap/data/...")` in package code: both depend on the working directory.
* Read lazily, inside a function, not at import time. Import time reads break `pytest --doctest-modules`, pdoc, and any tool that imports the module.
* Treat package data as read only. Never write into `files("pyap")`; installed folders may not be writable.

## Formats and caching

| Format | Use when | Notes |
|---|---|---|
| Parquet | Default for tabular data | Keeps dtypes, compressed, fast. Add `pyarrow` to `[project.dependencies]`. |
| CSV | Small tables people edit by hand, or no `pyarrow` | Pass `dtype=` so types do not shift between reads. |
| JSON or TOML | Configuration, lookup tables | `json.loads(path.read_text())`. |

Cache loaders with `functools.cache` so the file is read once per process. Every caller then shares one object, so copy before changing it in place (`load_movies().copy()`). Data that depends on the session (a user's upload, a filtered view) belongs in reactive state, not a module level cache; see `py-structure-shiny`.

## User supplied and external data

Take a path argument and fall back to the bundled file:

```python
from pathlib import Path

import pandas as pd

from pyap.datasets import load_movies


def load_movies_from(path: str | Path | None = None) -> pd.DataFrame:
    """Load movies from `path`, or the bundled dataset when `path` is None."""
    if path is None:
        return load_movies()
    return pd.read_parquet(Path(path).expanduser())
```

For deployed apps, read the location from an environment variable at startup (`os.environ.get("PYAP_DATA")`) and pass it in. Validate the file (exists, columns present) with the patterns in `py-defensive-prog`.

## Documenting datasets

Document the dataset on its loader: every column with type and meaning under `Returns`, the origin under `Notes`, and a doctest that loads it. The full pattern is in `py-document-pkg` ("Documenting data and constants").

## Static resources for Shiny

### `www/` and `static_assets`

Put browser files in `src/<pkg>/www/` and pass that folder to `App`. `static_assets` must be an absolute path; a relative path raises `ValueError: static_assets must be an absolute path`. Build it from `__file__`, as py-shiny's error message recommends:

<!-- skill-test: file: src/pyap/app.py -->
```python
"""Shiny app for exploring the movies data."""

from pathlib import Path

from shiny import App, Inputs, Outputs, Session, ui

from pyap.modules import var_input_server, var_input_ui

WWW = Path(__file__).parent / "www"

app_ui = ui.page_fluid(
    ui.head_content(ui.tags.link(rel="stylesheet", href="style.css")),
    ui.tags.img(src="logo.png", alt="Movies logo"),
    var_input_ui("vars"),
)


def server(input: Inputs, output: Outputs, session: Session) -> None:
    """Server logic for the movies app."""
    var_input_server("vars")


app = App(app_ui, server, static_assets=WWW)
```

A string or `Path` mounts the folder at `/`, so `www/style.css` is served as `/style.css`. To keep a prefix (closer to R's `addResourcePath()`), pass a dict:

<!-- skill-test: skip: fragment -->
```python
app = App(app_ui, server, static_assets={"/www": WWW})
# then: ui.tags.img(src="www/logo.png")
```

### `ui.include_css()` and `ui.include_js()`

For one stylesheet or script, skip `static_assets`. These take a file path, copy the file into a hashed `lib/` route, and add the tag for you:

<!-- skill-test: skip: fragment -->
```python
ui.page_fluid(
    ui.include_css(WWW / "style.css"),                   # <link> to a cached copy
    ui.head_content(ui.include_js(WWW / "app.js")),      # <script> in <head>
    ui.include_css(WWW / "print.css", method="inline"),  # <style> in the page
)
```

`method="link_files"` also serves the other files in the same folder (for CSS that loads fonts or JS that imports modules). Keep only safe files in that folder.

### Choosing

| Need | Use |
|---|---|
| One or two CSS or JS files | `ui.include_css()` / `ui.include_js()` |
| Images, fonts, many files, or files referenced by URL | `App(static_assets=...)` plus `ui.tags.img(src=...)`, `ui.tags.link(href=...)` |
| CSS loaded by a module | `ui.include_css()` inside the module UI, so the module carries its own style |

## Multiple app variants

Each variant is a module in the package that builds its own `app`. Shared resources stay in `www/`; variant specific ones go in a subfolder.

```
src/pyap/
├── app.py          # app = App(...)  full version
├── app_lite.py     # app = App(...)  minimal layout
└── www/
    ├── style.css
    └── lite/
        └── lite.css
```

Run any variant by module path, from any folder, once the package is installed:

```bash
uv run shiny run pyap.app:app
uv run shiny run pyap.app_lite:app
```

For deployment, a one line `app.py` in the deploy folder imports the variant from the installed package (list `pyap` in that folder's `requirements.txt`):

<!-- skill-test: file: app.py -->
```python
from pyap.app_lite import app  # noqa: F401
```

Launcher functions and the deployed `app.py` are covered in `py-structure-shiny`.

## Fixing file-not-found errors

1. Search package code for relative paths: `grep -rnE "read_(csv|parquet)\(\"|open\(\"" src/`. Replace each with `files("<pkg>")` or `Path(__file__).parent`.
2. Confirm the file is inside `src/<pkg>/`, not at the project root.
3. Build the wheel and list it (`unzip -l dist/*.whl`). Missing: add `package-data` (setuptools), `force-include` or a `.gitignore` change (hatchling).
4. Install the wheel into a clean environment and import from another folder:

   ```bash
   uv venv /tmp/check && VIRTUAL_ENV=/tmp/check uv pip install dist/*.whl
   cd / && /tmp/check/bin/python -c "from pyap import load_movies; print(load_movies().shape)"
   ```

5. Browser 404 for a CSS or image: check `static_assets` is set, the path is absolute, and the URL matches the mount (`/style.css` for a folder, `/www/style.css` for `{"/www": WWW}`).
6. An editable install (`uv sync`) reads from `src/`, so it hides wheel problems. Step 4 is the real test.

## Critical rules

* No working directory relative paths in package code.
* Package data lives in `src/<pkg>/`; raw data and preparation scripts live in `data-raw/`.
* Read with `importlib.resources.files()`; build `static_assets` paths from `Path(__file__).parent`; both must be absolute or package relative.
* Read lazily and cache; never read files at import time.
* Never write into the installed package folder.
* After adding any data or asset file, build the wheel and confirm it is inside.
* Add the reader for each format (`pyarrow` for parquet) to `[project.dependencies]`.

## Common follow-up skills

* `py-document-pkg`: documenting the dataset loader and its columns.
* `py-manage-deps`: declaring `pyarrow` and other readers.
* `py-structure-shiny`: app entry points, variants, and session state.
* `py-defensive-prog`: validating user supplied files.
* `py-test-shiny`: tests that read package data.
* `py-logging`: logging which data file was loaded.
* `py-shinyelectron-pkg`: bundling data and `www/` into a desktop app.
* `shiny-py-app-pkgs`: package layout and `pyproject.toml` basics.
