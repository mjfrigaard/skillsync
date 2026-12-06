---
name: py-program
description: >
  Default conventions for writing, structuring, and maintaining Python code
  and analysis scripts: project layout, script structure, naming and style
  (Posit py-shiny conventions), type hints, pathlib, pytest basics, data
  frame library choice, statistical reporting, and reproducibility with uv. Use for any Python
  programming task (new scripts, functions, refactoring, debugging, analysis
  pipelines) that a more specific py-* skill does not cover.
---

# py-program

## Purpose

General-purpose conventions for writing, structuring, and maintaining Python code and analysis scripts: project layout, script structure, naming and style, type hints, testing basics, statistical reporting, package selection, and reproducibility. This is the default skill for any Python programming task that a more specific skill does not cover (package structure, Shiny code, docstrings, dependencies, data files, error handling, or logging). The R counterpart is `r-program`.

## Source

Primary: Posit's [py-shiny](https://github.com/posit-dev/py-shiny) repository: `AGENTS.md` (code style), `memory-bank/documentationStyle.md` (docstrings), `pyproject.toml`, `pyrightconfig.json`, `pytest.ini`, and `Makefile`; the [Shiny for Python install guide](https://shiny.posit.co/py/get-started/install.html) (uv first).  
General practice: the [Python Packaging User Guide](https://packaging.python.org/), the [Scientific Python Development Guide](https://learn.scientific-python.org/development/), and the [uv docs](https://docs.astral.sh/uv/).  
Further reading: Research Software Engineering with Python: https://github.com/merely-useful/py-rse; Python for Data Analysis: https://github.com/wesm/pydata-book; Python Polars: The Definitive Guide: https://github.com/jeroenjanssens/python-polars-the-definitive-guide.

## When to use this skill

* Writing a new Python script, function, or analysis pipeline.
* Refactoring existing Python code.
* Deciding how to lay out a Python project.
* Debugging code and needing a style or structure baseline.
* Writing basic tests or statistical summaries.
* Any general Python question not covered by a more specialized skill below.

Read the more specialized skill instead when the task is mainly about:

| Task | Skill |
|---|---|
| `pyproject.toml`, src layout, Shiny Core overview | `shiny-py-app-pkgs` |
| Dependencies, extras, groups, `uv add`, imports | `py-manage-deps` |
| Docstrings and documentation sites | `py-document-pkg` |
| Data files inside a package, `importlib.resources` | `py-manage-data` |
| Shiny modules, `app.py`, launch functions | `py-structure-shiny` |
| Testing Shiny modules and apps | `py-test-shiny` |
| Exceptions, input validation, `req()` | `py-defensive-prog` |
| Logging | `py-logging` |
| Call trees for documentation | `py-fun-call-stack` |
| Desktop installer from a Shiny package | `py-shinyelectron-pkg` |

## Step-by-step workflow

### 1. Keep each pipeline step simple

Method chains are fine; complexity inside one step is not. Each step should do one thing. Break multi-column transformations into named stages and check the result (`.shape`, `.info()`, `.describe()`, `.isna().sum()`) after filters, joins, or any transform that could introduce missing or infinite values.

<!-- skill-test: skip: fragment -->
```python
# good: one operation per step
result = (
    data.query("x > 0")
    .assign(log_x=lambda d: np.log(d["x"]))
    .groupby("group", as_index=False)
    .agg(mean_log_x=("log_x", "mean"))
)
```

<!-- skill-test: skip: fragment -->
```python
# bad: cleaning, scaling, and combining in one assign()
result = data.assign(
    x_scaled=lambda d: (np.log(d["x"].clip(lower=0) + 1) - np.log(d["x"] + 1).mean())
    / np.log(d["x"] + 1).std(),
    outcome=lambda d: d["x_scaled"] * d["z"].astype("category").cat.codes,
)
```

Instead, split it into labeled stages (clean, then scale, then combine), each with its own `.assign()` and a comment naming the stage. Never use `inplace=True` or chained indexing (`df["a"][mask] = 0`); assign with `.loc[mask, "a"] = 0` or return a new frame.

### 2. Structure projects as packages

Structure every project that has reusable functions as an installable package with the src layout, even analysis-only projects. Create it with `uv init --package`, which writes `pyproject.toml`, `.python-version`, and `src/<name>/__init__.py` with the `uv_build` backend:

```bash
uv init --package --python 3.12 myproj
```

```
myproj/
├── pyproject.toml      # metadata, dependencies, tool settings
├── uv.lock             # committed lockfile
├── .python-version     # committed Python pin
├── src/myproj/         # functions (with docstrings and type hints)
│   ├── __init__.py
│   └── summaries.py
├── tests/              # pytest tests
├── data/raw/           # untouched input data
├── scripts/            # analysis scripts that import myproj
└── notebooks/          # exploratory notebooks or Quarto files
```

py-shiny itself builds with setuptools; any standard backend works, and `uv_build` needs no configuration for a src layout. The src layout means `import myproj` only works after `uv sync` installs it (in editable mode), so tests run against the installed package, not the working directory. For `pyproject.toml` details and the Shiny Core app layout, read `shiny-py-app-pkgs`; for data bundled inside the package, read `py-manage-data`.

Build every path with `pathlib.Path` from a known anchor (never `os.chdir()` or string concatenation). Scripts anchor on their own location, so they run from any working directory:

```python
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "data" / "raw" / "trial.csv"
```

### 3. Structure standalone scripts consistently

Put the work in functions and call them from `main()` behind an `if __name__ == "__main__":` guard, so the script can be imported and tested. Order the file as: docstring, imports, constants, functions, `main()`.

A one-off script outside a project can declare its own dependencies with inline script metadata ([PEP 723](https://peps.python.org/pep-0723/)), which uv reads and locks:

```bash
uv init --script scripts/fit_model.py --python 3.12
uv add --script scripts/fit_model.py numpy pandas statsmodels
uv lock --script scripts/fit_model.py     # writes fit_model.py.lock
uv run scripts/fit_model.py
```

<!-- skill-test: file: scripts/fit_model.py -->
```python
# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "numpy>=2.5.5",
#     "pandas>=3.1.2",
#     "statsmodels>=0.15.0",
# ]
# ///
"""Fit a dose-response model to the trial data."""

from __future__ import annotations

import platform
import sys
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "data" / "raw" / "trial.csv"
SEED = 12345


def load_data(path: Path) -> pd.DataFrame:
    """Read the raw trial data and check its columns."""
    data = pd.read_csv(path)
    expected = {"group", "dose", "response"}
    if not expected <= set(data.columns):
        raise ValueError(f"expected columns {expected}, got {set(data.columns)}")
    return data


def session_info(packages: list[str]) -> None:
    """Print the Python version, platform, and package versions."""
    print(f"python {sys.version.split()[0]} on {platform.platform()}")
    for pkg in packages:
        print(f"{pkg} {version(pkg)}")


def main() -> None:
    rng = np.random.default_rng(SEED)

    # load data
    data = load_data(DATA_FILE)

    # inspect
    print(data.shape)
    print(data.describe())

    # analysis
    sample = data.sample(frac=0.8, random_state=rng)
    fit = smf.ols("response ~ dose + C(group)", data=sample).fit(cov_type="HC3")
    estimates = pd.concat([fit.params, fit.conf_int()], axis=1)
    estimates.columns = ["estimate", "ci_low", "ci_high"]
    print(estimates.round(3))

    # session info
    session_info(["pandas", "numpy", "statsmodels"])


if __name__ == "__main__":
    main()
```

Inside a project, skip the metadata block: scripts in `scripts/` use the project environment (`uv run scripts/fit_model.py`) and import functions from the package.

### 4. Name, format, and type everything

These follow Posit's py-shiny `AGENTS.md`:

* Naming follows PEP 8: `snake_case` for functions, variables, and modules; `PascalCase` for classes; `UPPER_CASE` for constants; a leading underscore for private helpers and modules (`_utils.py`). Choose names that state intent (`required_level`, not `level`).
* Put all imports at the top of the file, grouped as standard library, third party, then local.
* Call functions with named arguments for everything after the first positional one: `scatter_plot(movies, x="critics_score", alpha=0.4)`.
* Use a constant for a value repeated across modules; inline a value used once.
* Start modules with `from __future__ import annotations`, annotate every signature (including `-> None`), write `T | None` instead of `Optional[T]`, and use `Literal["a", "b"]` instead of an `Enum` for string options.
* Write NumPy style (numpydoc) docstrings: a one-line summary, then `Parameters`, `Returns`, `Raises` sections with dashed underlines, bare parameter names (types come from the annotations), and `:` as the `Returns` placeholder. For doc sites and examples, read `py-document-pkg`.

Posit formats with black, sorts imports with isort (`profile = "black"`), lints with flake8 plus flake8-bugbear, and type checks with pyright in strict mode (`uv run make format check-lint check-types check-pyright`). In a project that already uses that toolchain, keep it. In a new project, ruff reproduces the same checks in one tool (`ruff format` is black compatible; `I` is isort; `E`, `W`, `F`, `B` are flake8 and bugbear), and pyright runs from a `pyrightconfig.json`:

```toml
[tool.ruff]
src = ["src"]

[tool.ruff.lint]
select = ["E", "W", "F", "B", "I"]
ignore = ["E501"]    # line length is left to the formatter, as in py-shiny
```

```json
{
  "include": ["src", "tests"],
  "typeCheckingMode": "strict"
}
```

```bash
uv add --dev ruff pyright pandas-stubs
uv run ruff format . && uv run ruff check --fix . && uv run pyright
```

Strict pyright needs stubs for untyped libraries (`pandas-stubs`); py-shiny generates others into a `typings/` folder (`make typings`). mypy is an acceptable alternative where a project already uses it.

### 5. Write tests for non-trivial functions

Use pytest for any function longer than a few lines. Mirror the package modules in `tests/` (`src/myproj/summaries.py` and `tests/test_summaries.py`), name tests for the behavior they check, and cover edge cases: empty data, missing values, a single row, missing columns.

<!-- skill-test: file: src/myproj/summaries.py -->
```python
# src/myproj/summaries.py
"""Group summaries."""

from __future__ import annotations

import numpy as np
import pandas as pd


def group_means(data: pd.DataFrame, outcome: str, group: str) -> pd.DataFrame:
    """
    Calculate group means and standard errors.

    Parameters
    ----------
    data
        A data frame containing both columns.
    outcome
        Name of the numeric outcome column.
    group
        Name of the grouping column.

    Returns
    -------
    :
        One row per group with columns ``group``, ``mean``, ``se``, and ``n``.

    Raises
    ------
    ValueError
        If ``data`` is empty or a column is missing.
    """
    if data.empty:
        raise ValueError("data cannot be empty")
    missing = {outcome, group} - set(data.columns)
    if missing:
        raise ValueError(f"columns not in data: {sorted(missing)}")

    summary = data.groupby(group, as_index=False).agg(
        mean=(outcome, "mean"),
        sd=(outcome, "std"),
        n=(outcome, "count"),
    )
    summary["se"] = summary["sd"] / np.sqrt(summary["n"])
    return summary.loc[:, [group, "mean", "se", "n"]]
```

```python
# tests/test_summaries.py
import pandas as pd
import pytest

from myproj.summaries import group_means


@pytest.fixture
def df() -> pd.DataFrame:
    return pd.DataFrame({"g": ["a", "a", "b", "b"], "y": [1.0, 3.0, 2.0, None]})


def test_group_means_returns_one_row_per_group(df: pd.DataFrame) -> None:
    result = group_means(df, "y", "g")
    assert list(result["g"]) == ["a", "b"]
    assert result.loc[0, "mean"] == pytest.approx(2.0)


def test_group_means_ignores_missing_values(df: pd.DataFrame) -> None:
    assert group_means(df, "y", "g").loc[1, "n"] == 1


def test_group_means_rejects_empty_data() -> None:
    with pytest.raises(ValueError, match="cannot be empty"):
        group_means(pd.DataFrame(), "y", "g")


@pytest.mark.parametrize("col", ["y", "g"])
def test_group_means_rejects_missing_column(df: pd.DataFrame, col: str) -> None:
    with pytest.raises(ValueError, match="columns not in data"):
        group_means(df.drop(columns=col), "y", "g")
```

Configure pytest strictly (py-shiny's `pytest.ini` uses `--strict-markers` and turns warnings into errors, ignoring only named third party warnings) and run it with `uv run pytest` (`-x` stops at the first failure):

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = ["-ra", "--strict-markers", "--strict-config"]
xfail_strict = true
filterwarnings = ["error"]
```

Compare floats with `pytest.approx()` and data frames with `pd.testing.assert_frame_equal()`, never `==`. For Shiny modules and end-to-end tests, read `py-test-shiny`.

### 6. Validate inputs and fail fast

Check arguments at the top of a function and raise a specific built-in exception (Posit: type specific handling, never a broad `except Exception`, and document raised exceptions in the docstring) (`ValueError` for bad values, `TypeError` for bad types, `FileNotFoundError` for missing files) whose message states what was expected and what was received. Do not use `assert` for input checks, since `python -O` removes it. Catch only the exceptions you expect around external operations (file I/O, network calls) and chain them with `raise ... from err`:

```python
from pathlib import Path

import pandas as pd


def read_trial(path: Path) -> pd.DataFrame:
    try:
        return pd.read_csv(path)
    except FileNotFoundError as err:
        raise FileNotFoundError(f"trial data not found at {path}") from err
```

For richer patterns (custom exceptions, Shiny `req()` and `validate`, pairing with logging), read `py-defensive-prog`.

### 7. Report statistical results carefully

* Check model assumptions (residual plots, `scipy.stats` normality and variance tests) before running parametric tests.
* Fit models with `statsmodels` (formula API: `smf.ols()`, `smf.logit()`); use `scikit-learn` for prediction tasks, not inference.
* Use robust standard errors (`.fit(cov_type="HC3")`) when heteroskedasticity is plausible.
* Report confidence intervals (`fit.conf_int()`) alongside point estimates, as in the script above.
* Build publication tables with `great_tables` (Posit) from a tidy data frame of estimates.

### 8. Choose packages deliberately

* Data frames: pandas by default. py-shiny's examples, API examples, and templates import pandas in 32 files and polars in none, and its bundled Shiny skill uses pandas throughout. Shiny's `@render.data_frame` accepts both, so use polars when a project already does or data size demands it. py-shiny's library code stays agnostic through narwhals (access columns with `.get_column(name)`, never `frame[name]`), which application code rarely needs.
* Arrays and statistics: numpy, scipy, statsmodels.
* Plots: matplotlib, seaborn, or plotnine (all used in py-shiny's examples).
* Colors: colorblind-safe only. Use `viridis` (or `cividis`) for continuous scales and `Set2`, `tab10`, or seaborn's `"colorblind"` palette for categories. Never `jet`, `rainbow`, or red and green pairs.
* Minimize dependencies: prefer the standard library (`pathlib`, `csv`, `statistics`, `itertools`) or a package already declared over a niche new one. Add any new package with `uv add` and say so in the change.
* Use the conventional aliases: `import numpy as np`, `import pandas as pd`, `import polars as pl`, `import matplotlib.pyplot as plt`. Import style and optional imports are covered in `py-manage-deps`.

### 9. Make every result reproducible

* Commit `uv.lock` and `.python-version`; a fresh clone runs `uv sync` (or `uv sync --locked` in CI, which fails if the lockfile is stale) to get the same versions.
* Create one random generator per run, `rng = np.random.default_rng(SEED)`, and pass it (or the seed) to every function that draws randomness (`DataFrame.sample(random_state=rng)`, scikit-learn's `random_state=`). Never rely on the global `np.random.seed()`.
* End analysis scripts by printing the Python version and the versions of the packages used (`session_info()` above), or record `uv tree --depth 1`.
* Run code through `uv run` so it always uses the synced project environment.

## Critical rules

* No complex logic inside one chain step: split it into named stages.
* No `from module import *`.
* No mutable default arguments (`def f(x=[])`); use `None` and create the object inside.
* No bare `except:` or broad `except Exception:` that swallows errors; catch specific exceptions.
* No `os.chdir()` and no hard coded absolute paths; use `pathlib.Path` from a known anchor.
* No `inplace=True` and no chained indexing assignment in pandas.
* No `iterrows()` or Python loops over rows when a vectorized method exists.
* No imports inside functions, except optional dependencies (read `py-manage-deps`) or to break an import cycle.
* No positional arguments after the first in calls to functions with several parameters; name them.
* No `print()` in package functions; return values, and use `logging` (read `py-logging`). `print()` is fine in scripts.
* No global random state; always seed a `numpy.random.Generator`.
* No `== None` or `== True`; use `is None` and plain truthiness.
* No default color maps that are not colorblind-safe.
* Every function signature has type hints and every public function has a numpydoc docstring.
* Every analysis script ends with session info, and `uv.lock` is committed.
* When modifying someone else's code: keep their naming, do not refactor unrelated code unless asked, mention (but do not silently fix) unrelated bugs, and match their formatting and line length.

## Common follow-up skills

* `shiny-py-app-pkgs`: package layout, `pyproject.toml`, and Shiny Core basics.
* `py-manage-deps`: declaring dependencies, extras, groups, and import style.
* `py-document-pkg`: full docstring conventions and documentation sites.
* `py-manage-data`: bundling and reading data files inside a package.
* `py-defensive-prog`: deeper error handling and validation patterns.
* `py-logging`: replacing `print()` with structured logging.
* `py-structure-shiny` and `py-test-shiny`: once the code becomes a Shiny app.
* `py-fun-call-stack`: documenting how functions call each other.
* `shell-style`: for `.sh` scripts that wrap Python commands.
