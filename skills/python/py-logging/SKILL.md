---
name: py-logging
description: >
  Adds logging to Python packages and Shiny for Python (Core) app packages
  with the standard library logging module: getLogger(__name__) in each
  module, a NullHandler in the library, handlers and levels configured only
  in the app entry point, choosing levels, session-aware log calls in
  modules and reactive code, rotating log files, environment-based dev and
  production settings, and keeping secrets out of logs. Use when adding
  logging, picking a log level, writing logs to files, or deciding where
  log calls and logging configuration belong.
---

# py-logging

## Purpose

Add logging to a Python package, including packages that hold a Shiny for Python app built with the Core API (never Express), using the standard library `logging` module. Package modules create loggers and emit records; only the app's entry point decides where records go and which levels are kept. The R counterpart is the `r-logging` skill.

## Source

Posit (primary):

* py-shiny source: modules use `logging.getLogger(__name__)` (`shiny/bookmark/_restore_state.py`); `run_app(log_level=...)` and `shiny run --log-level` set uvicorn's loggers (`shiny/_main/_run.py`); uncaught reactive errors are printed with `traceback.print_exc()` and `warnings.warn()` (`shiny/reactive/_reactives.py`). Repo: https://github.com/posit-dev/py-shiny
* Sessions: `session.id` and `session.on_ended()` (`shiny/session/_session.py`; module sessions share the root id).

Python:

* Logging HOWTO, "Configuring Logging for a Library": https://docs.python.org/3/howto/logging.html
* Logging Cookbook: https://docs.python.org/3/howto/logging-cookbook.html
* `logging.config.dictConfig` and `logging.handlers.RotatingFileHandler`: https://docs.python.org/3/library/logging.config.html

General practice: Research Software Engineering with Python: https://github.com/merely-useful/py-rse (logging chapter).

---

## When to use this skill

The user wants to add logging to a Python package or Shiny for Python app package, is choosing a log level, wants logs in a file, needs different logging in development and production, or is unsure where logger configuration belongs.

---

## Step-by-step workflow

### 1. Use the standard library

`logging` needs no dependency, and every library the app uses (shiny, uvicorn, pandas) already logs through it. A third-party logger such as loguru is an option for an application's own output, but package modules should still emit through `logging` so the app (or a test) can control them.

### 2. One logger per module

At the top of every module that logs:

```python
import logging

logger = logging.getLogger(__name__)
```

`__name__` gives `pyap.data`, `pyap.mod_upload`, and so on, so every logger sits under the `pyap` parent and one setting on `pyap` controls them all. Never log through the root logger (`logging.info(...)`) in package code.

### 3. Add a NullHandler in the package

<!-- skill-test: file: src/pyap/__init__.py -->

```python
# src/pyap/__init__.py
"""A Shiny for Python app-package."""

import logging

logging.getLogger(__name__).addHandler(logging.NullHandler())
```

This is the only logging setup the library does. It keeps the package silent when imported by someone who has not configured logging, and leaves every decision to the application. Package modules never call `basicConfig()`, `dictConfig()`, `setLevel()`, or `addHandler()` with a real handler.

### 4. Configure logging in the entry point only

Keep the configuration in one function and call it from the launcher. Read the level and log file from environment variables so development and production differ without code changes.

<!-- skill-test: file: src/pyap/logs.py -->

```python
# src/pyap/logs.py
"""Logging setup for the pyap app. Called only from the entry point."""

import logging
import logging.config
import os


def configure_logging(level: str | None = None, log_file: str | None = None) -> None:
    level = (level or os.environ.get("PYAP_LOG_LEVEL", "INFO")).upper()
    log_file = log_file or os.environ.get("PYAP_LOG_FILE")

    handlers: dict[str, dict] = {
        "console": {"class": "logging.StreamHandler", "formatter": "default"},
    }
    if log_file:
        handlers["file"] = {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": log_file,
            "maxBytes": 1_000_000,
            "backupCount": 5,
            "encoding": "utf-8",
            "formatter": "default",
        }

    logging.config.dictConfig({
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "default": {
                "format": "%(asctime)s %(levelname)-8s %(name)s: %(message)s",
            },
        },
        "handlers": handlers,
        "root": {"level": "WARNING", "handlers": list(handlers)},
        "loggers": {"pyap": {"level": level}},
    })
    logging.captureWarnings(True)
```

Rules:

* `disable_existing_loggers: False` is required; the default `True` silences loggers that already exist and are not named in the config (shiny's, pandas', and any module logger outside `pyap`).
* Handlers sit on the root logger, so warnings from other libraries reach the same console and file. The `pyap` logger only sets its own level.
* `captureWarnings(True)` sends `warnings.warn()` output to the `py.warnings` logger.
* `RotatingFileHandler` caps each file at `maxBytes` and keeps `backupCount` old files. Use `TimedRotatingFileHandler` to rotate by day instead.

### 5. Call it from run() and from an app factory

<!-- skill-test: skip: fragment with app_ui and server left out -->

```python
# src/pyap/app.py
import logging

from shiny import App, Inputs, Outputs, Session, render, req, run_app, ui

from pyap.logs import configure_logging

logger = logging.getLogger(__name__)

# ... app_ui and server() ...

app = App(app_ui, server)


def create_app() -> App:
    configure_logging()
    return app


def run() -> None:
    configure_logging()
    logger.info("Launching pyap")
    run_app("pyap.app:app", launch_browser=True)
```

* `uv run pyap` (the `[project.scripts]` entry) calls `run()`, which configures logging before uvicorn starts. uvicorn's own config leaves the root handlers in place.
* `shiny run` and `--reload` import the app in a fresh process, so `run()` never executes there. Point them at the factory: `uv run shiny run --factory pyap.app:create_app --reload`.
* Deployments that import `pyap.app:app` directly (Posit Connect, a plain `app.py`) need `configure_logging()` called in that deployment file before the import.
* `log_level=` on `run_app()` and `--log-level` on `shiny run` set uvicorn's server and access logs, not the package's.
* Records emitted while modules are imported (for example data loaded at module level) happen before `configure_logging()` runs and are dropped by the `NullHandler`.

### 6. Choose the level

| Level | Call | When to use |
|---|---|---|
| CRITICAL | `logger.critical()` | The app cannot continue (rare in a package) |
| ERROR | `logger.error()`, `logger.exception()` | An operation failed and was caught |
| WARNING | `logger.warning()` | Unexpected but handled: a rejected upload, a fallback used |
| INFO | `logger.info()` | Milestones: launch, session start and end, data loaded, significant user actions |
| DEBUG | `logger.debug()` | Developer detail: module start, reactive triggers, input names |

Set `PYAP_LOG_LEVEL=DEBUG` in development and leave production at `INFO`. Inside an `except` block, use `logger.exception("...")`; it logs at ERROR and adds the traceback.

### 7. Log in modules and reactive code

Pass values as arguments (`%s`, `%d`) instead of f-strings, so the message is only built when the level is enabled. Include the session id so lines from different users can be told apart.

<!-- skill-test: skip: fragment of app.py -->

```python
# src/pyap/app.py
def server(input: Inputs, output: Outputs, session: Session):
    logger.info("Session %s started", session.id)
    session.on_ended(lambda: logger.info("Session %s ended", session.id))
    upload_server("upload")
```

<!-- skill-test: skip: fragment of a module file -->

```python
# src/pyap/mod_upload.py
logger = logging.getLogger(__name__)


@module.server
def upload_server(input: Inputs, output: Outputs, session: Session):
    logger.debug("upload_server started (session %s)", session.id)

    @reactive.effect
    @reactive.event(input.file)
    def _read_upload():
        file = input.file()[0]
        try:
            df = check_movies(pd.read_csv(file["datapath"]))
        except (pd.errors.ParserError, PyapError) as e:
            logger.warning("Upload %r rejected (session %s): %s", file["name"], session.id, e)
            ui.notification_show(f"Could not use {file['name']}: {e}", type="error")
            return
        logger.info("Upload %r accepted: %d rows (session %s)", file["name"], len(df), session.id)
```

* A module's `session.id` is the same as the app session's id.
* Log at the edges of an operation (start, result, failure), not on every reactive invalidation; DEBUG inside a `@render` function runs on every redraw.
* Shiny prints uncaught reactive errors with `traceback.print_exc()`, which bypasses `logging`. Catch boundary errors yourself (see `py-defensive-prog`) so they reach the log file.

### 8. Keep secrets and personal data out

* Never log passwords, tokens, API keys, connection strings, or request headers.
* Log input names, row counts, and file names, not the content of free-text inputs or uploaded data.
* Do not log the whole environment (`os.environ`) or config objects that hold credentials.

### 9. Test log output

`pytest`'s `caplog` fixture captures records without any configuration:

<!-- skill-test: file: tests/test_logs.py -->

```python
import logging

from pyap.data import load_movies


def test_load_logs_rows(caplog):
    with caplog.at_level(logging.INFO, logger="pyap"):
        load_movies()
    assert "Loaded" in caplog.text
```

---

## Critical rules

* Every module: `logger = logging.getLogger(__name__)`. Never call `logging.info()` and friends on the root logger from package code.
* The package adds only a `NullHandler` to its top logger. Handlers, levels, and formats are set once, in `configure_logging()`, called from the entry point (`run()`, `create_app()`, or the deployment file).
* Use `dictConfig` with `disable_existing_loggers: False`.
* Use `%s` arguments, not f-strings, in log calls; use `logger.exception()` in `except` blocks.
* Include `session.id` in session-scoped messages.
* Control level and file with environment variables (`PYAP_LOG_LEVEL`, `PYAP_LOG_FILE`); rotate log files.
* Never log secrets or user-entered content.

---

## Common follow-up skills

* `py-defensive-prog`: the try/except handlers that write to these loggers
* `py-structure-shiny`: where `run()`, `create_app()`, and modules live
* `py-test-shiny`: testing log output and error paths
* `py-manage-deps`: dependency groups if a third-party logger is added
* `py-program`: general Python conventions
* `shiny-py-app-pkgs`: overview of Shiny for Python app packages
* `py-fun-call-stack`: map the call tree from `run()` to see where log calls belong
