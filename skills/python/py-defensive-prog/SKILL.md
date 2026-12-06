---
name: py-defensive-prog
description: >
  Adds defensive programming to Python packages and Shiny for Python (Core)
  app packages: where to handle errors, try/except/else/finally with
  specific exceptions, custom exception classes and chaining, warnings,
  input and data frame validation, and Shiny's req(), SafeException,
  notifications, and modals. Use when adding error handling, writing
  custom exceptions, validating function inputs or uploaded data, showing
  errors to app users, or tracking down silent failures in reactive code.
---

# py-defensive-prog

## Purpose

Apply defensive programming to a Python package, including packages that hold a Shiny for Python app built with the Core API (never Express). Covers where error handling belongs, how to raise and catch exceptions the Python way, how to validate inputs and data frames, how Shiny reports errors to users, and what not to wrap. The R counterpart is the `r-defensive-prog` skill.

## Source

Posit (primary):

* py-shiny source: `shiny/types.py` (`SafeException`, `SilentException`, `SilentCancelOutputException`, `NotifyException`), `shiny/_validation.py` (`req()`), `shiny/_app.py` (`sanitize_errors`), `shiny/reactive/_reactives.py` and `shiny/session/_session.py` (how effects and outputs handle exceptions). Repo: https://github.com/posit-dev/py-shiny
* py-shiny `AGENTS.md`, "Error Handling" section.
* Shiny for Python reactivity docs: https://shiny.posit.co/py/docs/reactive-foundations.html (`req()` gating).

Python:

* PEP 8, "Programming Recommendations" (exceptions): https://peps.python.org/pep-0008/
* Errors and exceptions tutorial (chaining, `ExceptionGroup`): https://docs.python.org/3/tutorial/errors.html
* `warnings` module: https://docs.python.org/3/library/warnings.html

General practice: Research Software Engineering with Python: https://github.com/merely-useful/py-rse (error handling chapter).

---

## When to use this skill

The user wants to add error handling to a Python package or Shiny for Python app package, is writing custom exceptions, needs to validate function arguments or a data frame, wants errors shown to app users in a friendly way, or sees outputs that go blank or sessions that disconnect without a clear cause.

---

## Where to handle errors

Catch exceptions at boundaries: places where the code meets something outside its control. Let everything else raise.

Boundaries that warrant handling:

* File reads and writes (`pd.read_csv()`, `open()`)
* Package data located with `importlib.resources.files()`
* Database queries and HTTP requests
* User uploads and other user-supplied values in a Shiny app
* The top of a `@reactive.effect` that does any of the above (an uncaught exception there ends the session)

Internal helpers that only work on values the package already checked do not need `try`. Over-wrapping hides the real error and its traceback.

---

## Step-by-step workflow

### 1. Define the package's exceptions

Put them in one module so callers can catch the package's errors as a group. Inherit from a built-in class too when it describes the error, so code that catches `ValueError` still works.

<!-- skill-test: file: src/pyap/errors.py -->

```python
# src/pyap/errors.py
"""Exceptions raised by pyap."""


class PyapError(Exception):
    """Base class for every error pyap raises on purpose."""


class DataLoadError(PyapError):
    """A data file could not be read."""


class SchemaError(PyapError, ValueError):
    """A data frame is missing columns or has the wrong types."""
```

### 2. try / except / else / finally at a boundary

Catch the specific exceptions the call can raise, translate them into the package's exception, and chain with `raise ... from e` so the original traceback is kept. Code that should run only on success goes in `else`, which keeps the `try` block to the one call that can fail.

<!-- skill-test: file: src/pyap/data.py -->

```python
# src/pyap/data.py
import logging
from importlib.resources import files

import pandas as pd

from pyap.errors import DataLoadError
from pyap.validate import check_movies

logger = logging.getLogger(__name__)


def movies_path() -> str:
    path = files("pyap") / "data" / "movies.csv"
    if not path.is_file():
        raise DataLoadError(f"movies.csv is not installed with pyap (looked in {path})")
    return str(path)


def load_movies(path: str | None = None) -> pd.DataFrame:
    path = path or movies_path()
    try:
        df = pd.read_csv(path)
    except FileNotFoundError as e:
        raise DataLoadError(f"No data file at {path}") from e
    except pd.errors.ParserError as e:
        raise DataLoadError(f"Could not parse {path}") from e
    else:
        logger.info("Loaded %d rows from %s", len(df), path)
        return check_movies(df)
```

Rules:

* Name the exception types. A bare `except:` also catches `KeyboardInterrupt` and `SystemExit`; `except Exception` belongs only at the outermost boundary (an effect, a CLI entry point), and it must log.
* Use `finally` (or a `with` block) for cleanup that must happen either way, such as closing a connection.
* Use `raise ... from e` when translating; use plain `raise` to re-raise after logging; use `from None` only when the original error would confuse the user.
* Prefer raising to returning a fallback value. Return a fallback (`None`, an empty `DataFrame`) only when the caller can carry on and the type hint says so (`pd.DataFrame | None`).

### 3. Validate inputs early

Check arguments at the top of public functions and raise `TypeError` for the wrong kind of value and `ValueError` (or a subclass) for the wrong value. For data frames, check the schema before any computation.

<!-- skill-test: file: src/pyap/validate.py -->

```python
# src/pyap/validate.py
import warnings

import pandas as pd

from pyap.errors import SchemaError

REQUIRED = {"title": "object", "critics_score": "number", "audience_score": "number"}


def check_movies(df: pd.DataFrame) -> pd.DataFrame:
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"df must be a pandas DataFrame, not {type(df).__name__}")
    missing = sorted(set(REQUIRED) - set(df.columns))
    if missing:
        raise SchemaError(f"Missing columns: {', '.join(missing)}")
    bad = [
        col for col, kind in REQUIRED.items()
        if kind == "number" and not pd.api.types.is_numeric_dtype(df[col])
    ]
    if bad:
        raise SchemaError(f"Columns must be numeric: {', '.join(bad)}")
    if df.empty:
        warnings.warn("movies data has no rows", UserWarning, stacklevel=2)
    return df
```

Use `assert` only for internal invariants, never for input checks (`python -O` removes asserts). For larger schemas, a library such as pandera can replace the hand-written checks; add it as a dependency only when the checks outgrow one function.

When a check should report every problem at once (Python 3.11+), collect them and raise an `ExceptionGroup`; callers handle each kind with `except*`:

<!-- skill-test: skip: fragment that needs a df with these columns -->

```python
errors = []
if not df["critics_score"].between(0, 100).all():
    errors.append(ValueError("critics_score must be 0 to 100"))
if not pd.api.types.is_numeric_dtype(df["runtime"]):
    errors.append(TypeError("runtime must be numeric"))
if errors:
    raise ExceptionGroup("movies data failed checks", errors)
```

### 4. Warnings for conditions that are not errors

Use `warnings.warn()` when the code can continue but the caller should know (empty data, a deprecated argument). Pass `stacklevel=2` so the warning points at the caller's line, and pick a category (`UserWarning`, `DeprecationWarning`, `RuntimeWarning`).

* A library never calls `warnings.simplefilter()` or `filterwarnings("ignore")` globally. To silence one known warning, wrap the call in `with warnings.catch_warnings(): warnings.simplefilter("ignore", SomeWarning)`.
* The app entry point can route warnings into logging with `logging.captureWarnings(True)` (see `py-logging`).
* Test them with `pytest.warns(UserWarning, match="no rows")`.

### 5. Gate reactive code with req()

`req()` raises `SilentException` when a value is falsy (`None`, `""`, `0`, `False`, an empty list), which stops the output or calc quietly. Use it for values that are not ready yet, such as an empty select or an unclicked button.

<!-- skill-test: skip: fragment of a server function -->

```python
@render.text
def summary():
    x = req(input.x())          # returns the value when it is truthy
    return f"Mean {x}: {movies[x].mean():.1f}"
```

* `req(value, cancel_output=True)` keeps the last rendered output instead of clearing it.
* Never pass a `DataFrame` to `req()`. Its truth value is ambiguous, so `req(df)` raises `ValueError` and the output shows an error. Use `req(df is not None)` or `req(len(df) > 0)`.
* `req()` hides the problem from the user. When the user must act, show a message instead (step 6).

### 6. Show user-correctable problems in the output

Shiny for Python has no `validate()`/`need()`. Raise `SafeException` from a render function; its message appears in place of the output, styled as an error.

<!-- skill-test: skip: fragment of a server function -->

```python
from shiny.types import SafeException


@render.plot
def scatterplot():
    df = filtered()
    if len(df) == 0:
        raise SafeException("No movies match the current filters.")
    return scatter_plot(df, input.x(), input.y())
```

Any other exception in a render function also shows its message, unless the app sets `app.sanitize_errors = True` (Posit Connect can turn this on). Then users see a generic message and only `SafeException` text gets through. So:

* Write `SafeException` messages for the user, and never put paths, queries, or secrets in them.
* Do not rely on raw exception text reaching users; it disappears in production.
* Use `SafeException` for conditions the user can fix. System failures belong in step 2 and in the logs.

### 7. Catch errors in effects and tell the user

An uncaught exception inside a `@reactive.effect` prints a traceback and closes the user's session (the browser greys out). Effects that touch a boundary need a `try` that logs and tells the user with a notification or modal.

<!-- skill-test: skip: fragment of a server function -->

```python
@reactive.effect
@reactive.event(input.file)
def _read_upload():
    file = input.file()[0]
    try:
        df = check_movies(pd.read_csv(file["datapath"]))
    except (pd.errors.ParserError, UnicodeDecodeError, PyapError) as e:
        logger.warning("Upload %r rejected (session %s): %s", file["name"], session.id, e)
        ui.notification_show(f"Could not use {file['name']}: {e}", type="error", duration=None)
        uploaded.set(None)
        return
    uploaded.set(df)
```

* `ui.notification_show(msg, type="error", duration=None)`: a toast that stays until closed. Use it for errors the user can retry.
* `ui.modal_show(ui.modal(msg, title="Could not load data", easy_close=True))`: blocks the page. Use it when the user must read and acknowledge the problem.
* Posit also provides `shiny.types.NotifyException`, which an effect can raise to show an error notification without a `try`. In shiny 1.9.0 its message is displayed as a tuple (`('message', True, False)`), so prefer an explicit `ui.notification_show()` until that is fixed.

### 8. Keep reactive code from failing silently

* A `try` that catches and does nothing (`except Exception: pass`) is a silent failure. Every handler logs (`logger.exception()` inside `except` records the traceback).
* `req()` on a value that is never truthy leaves an output blank forever. When an output stays blank, check its `req()` calls first.
* Data loaded at module level (outside `server()`) runs at import, before the app starts. Let it raise: a missing package file should stop the app at launch, not fail inside every session.

---

## What not to wrap

* Pure helpers such as `scatter_plot()` or `fmt_pct()`: test them instead.
* Every line of `server()`: wrap the boundary call, not the reactive function around it.
* `req()` and `SafeException`: they are control flow that Shiny expects to see raised; an `except Exception` around them swallows them.
* `KeyboardInterrupt`, `SystemExit`: never catch.

---

## Critical rules

* Catch at boundaries only, and catch specific exception classes.
* Every handler either re-raises, raises a chained package exception (`raise ... from e`), or logs and returns a documented fallback. A silent catch is a hidden bug.
* Custom exceptions live in `errors.py` and inherit from one package base class.
* Validate public function inputs at the top; `TypeError` for kind, `ValueError` for value. Never use `assert` for input checks.
* In Shiny, use `req()` for values that are not ready, `SafeException` for problems the user can fix, and a logged `try` plus `ui.notification_show()` or `ui.modal_show()` in effects that touch files, uploads, or networks.
* Assume `sanitize_errors` is on in production; only `SafeException` text reaches users.
* Never call `warnings.filterwarnings("ignore")` globally from package code.

---

## Common follow-up skills

* `py-logging`: the logger every handler writes to, and where logging is configured
* `py-structure-shiny`: where modules, `server()`, and the launcher live
* `py-test-shiny`: `pytest.raises`, `pytest.warns`, and testing reactive error paths
* `py-manage-data`: package data with `importlib.resources`
* `py-program`: general Python conventions
* `shiny-py-app-pkgs`: overview of Shiny for Python app packages
* `py-fun-call-stack`: map which functions sit behind a boundary
