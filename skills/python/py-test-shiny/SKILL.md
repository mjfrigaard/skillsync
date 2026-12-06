---
name: py-test-shiny
description: >
  Writes and reviews pytest tests for a Shiny for Python (Core API) app
  built as a src layout package: tests/ layout and conftest.py fixtures,
  unit tests for Shiny free utilities, in memory module and server tests
  with shiny.testserver.test_server(), smoke tests for create_app(),
  end-to-end tests with shiny.playwright controllers and
  create_app_fixture(), coverage with pytest-cov, and CI. Use when adding,
  fixing, or reviewing tests for a Shiny for Python app-package, testing a
  module server, or setting up Playwright tests.
---

# py-test-shiny

## Purpose

Write and review tests for a Shiny for Python app structured as a package. Covers the pytest layout, fixtures, unit tests for utilities, server and module tests with `shiny.testserver.test_server()` (the Python counterpart to R's `testServer()`), smoke tests, browser tests with Playwright controllers, coverage, and CI. This is the Python counterpart of `r-test-shiny`. Assumes the structure from `py-structure-shiny` (`create_app()`, `mod_<name>.py`, a root `app.py`).

## Source

Posit (primary):

* py-shiny source: `shiny/testserver/`, `shiny/pytest/_fixture.py` (`create_app_fixture()`), `shiny/playwright/controller/`, `shiny/run/` (`ShinyAppProc`), `tests/playwright/`, https://github.com/posit-dev/py-shiny
* py-shiny bundled skill references: `shiny/.agents/skills/shiny-for-python/references/test-server.md` and `testing.md`
* py-shiny `CHANGELOG.md`: `test_server()` and `local_server` added in 1.8.0
* Shiny for Python docs: https://shiny.posit.co/py/docs/end-to-end-testing.html, https://shiny.posit.co/py/docs/unit-testing.html

Python practice: pytest docs (https://docs.pytest.org), pytest-playwright, pytest-cov.

General practice: Research Software Engineering with Python: https://github.com/merely-useful/py-rse (testing chapter).

## When to use this skill

Writing or reviewing tests for a Shiny for Python app-package: unit tests for utilities, module server tests, fixtures, smoke tests, Playwright end-to-end tests, coverage, or CI.

---

## Setup

Requires `shiny>=1.8.0` for `shiny.testserver`. Test tools go in the dev group, never in `[project.dependencies]`:

```bash
uv add --dev pytest pytest-cov pytest-playwright
uv run playwright install chromium        # once per machine, for e2e only
```

```toml
# pyproject.toml
[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "--strict-markers"
markers = ["e2e: browser tests that launch the app"]
```

Layout (one test file per source file, browser tests in their own folder):

```
tests/
├── conftest.py          # shared fixtures, Agg backend
├── test_utils.py        # plain unit tests
├── test_mod_vars.py     # test_server() module tests
├── test_mod_scatter.py
├── test_app.py          # smoke tests on create_app()
└── e2e/
    └── test_e2e_app.py  # Playwright, marked e2e
```

Run:

| Action | Command |
|---|---|
| Fast suite (no browser) | `uv run pytest -m "not e2e"` |
| Browser tests | `uv run pytest -m e2e` |
| One test | `uv run pytest tests/test_utils.py::test_scatter_plot_sets_title` |
| Watch the browser | `uv run pytest -m e2e --headed` |
| Coverage | `uv run pytest -m "not e2e" --cov=pyap --cov-report=term-missing` |

Run the two marker groups as separate pytest commands. The sync Playwright fixtures leave an event loop running, and any `test_server()` test collected after them fails with `RuntimeError: test_server() cannot be used from within a running event loop`.

## Fixtures and conftest.py

`conftest.py` is loaded automatically; fixtures defined there are available to every test without imports (the counterpart of testthat `helper-*.R` files).

<!-- skill-test: file: tests/conftest.py -->

```python
# tests/conftest.py
import matplotlib
import pandas as pd
import pytest

matplotlib.use("Agg")  # no display needed for plot tests


@pytest.fixture
def movies_small() -> pd.DataFrame:
    return pd.DataFrame({
        "critics_score": [10, 50, 90],
        "audience_score": [20, 60, 80],
        "mpaa_rating": ["G", "PG", "R"],
    })
```

Keep data fixtures small and built in code. For a file fixture, store it in `tests/data/` and locate it from the test with `Path(__file__).parent / "data" / "name.csv"`; use the `tmp_path` fixture for files a test writes.

## Unit tests (Shiny free utilities)

<!-- skill-test: file: tests/test_utils.py -->

```python
# tests/test_utils.py
import matplotlib.pyplot as plt
import pytest
from matplotlib.figure import Figure

from pyap.utils import scatter_plot


def test_scatter_plot_returns_figure(movies_small):
    fig = scatter_plot(movies_small, "critics_score", "audience_score", "mpaa_rating")
    assert isinstance(fig, Figure)
    plt.close(fig)


def test_scatter_plot_sets_title(movies_small):
    fig = scatter_plot(movies_small, "critics_score", "audience_score",
                       "mpaa_rating", title="Hi")
    assert fig.axes[0].get_title() == "Hi"
    plt.close(fig)


@pytest.mark.parametrize("bad", ["nope", "missing"])
def test_scatter_plot_missing_column(movies_small, bad):
    with pytest.raises(KeyError, match=bad):
        scatter_plot(movies_small, bad, "audience_score", "mpaa_rating")
```

Test names describe behavior (`test_<function>_<behavior>`). Use `pytest.mark.parametrize` for scenario tables and `pytest.raises(..., match=)` for error messages.

## Server and module tests with test_server()

`shiny.testserver.test_server()` runs a server function against a mock session: no browser, no subprocess. `set_inputs()` flushes the reactive graph before returning, so outputs are current immediately.

| Call | Purpose |
|---|---|
| `test_server(server_fn)` / `test_server(app)` | Start a session; always use as a context manager |
| `ts.set_inputs(**{"id": value})` | Set inputs and flush |
| `ts.get_output("id")` | `TestServerValue`; compares equal to its value |
| `.status` | `"ok"`, `"error"`, `"silent"` (unset input or failed `req()`), `"never-rendered"` |
| `.error`, `.traceback` | Details when the render raised |
| `ts.is_ok` | No output in error |
| `ts.make_scope("mod")` | Use bare ids inside a module namespace |
| `ts.get_export("name")` | Values registered with `shiny.testmode.export_test_values()` |

A module server takes an `id` (and often extra arguments), so wrap it in a small server function. Expose its return value through a test only output:

<!-- skill-test: file: tests/test_mod_vars.py -->

```python
# tests/test_mod_vars.py
import pytest
from shiny import Inputs, Outputs, Session, render
from shiny.testserver import test_server

from pyap.mod_vars import vars_server


def wrapper_server(input: Inputs, output: Outputs, session: Session) -> None:
    vals = vars_server("vars")

    @render.text
    def vals_txt() -> str:
        v = vals()
        return f"{v['x']}|{v['y']}|{v['z']}"


@pytest.fixture  # function scope: a session remembers its inputs
def ts():
    with test_server(wrapper_server) as session:
        yield session


def test_vars_server_returns_selection(ts):
    ts.make_scope("vars").set_inputs(
        x="runtime", y="imdb_rating", z="genre", alpha=0.5, size=2
    )
    assert ts.get_output("vals_txt") == "runtime|imdb_rating|genre"


def test_vars_server_silent_until_inputs_set(ts):
    assert ts.get_output("vals_txt").status == "silent"
```

Feed reactive arguments with `reactive.value(...)` or a plain function, and check error paths through `.status` and `.error`:

<!-- skill-test: file: tests/test_mod_scatter.py -->

```python
# tests/test_mod_scatter.py
from shiny import Inputs, Outputs, Session, reactive
from shiny.testserver import test_server

from pyap.mod_scatter import scatter_server

GOOD = {"x": "critics_score", "y": "audience_score", "z": "mpaa_rating",
        "alpha": 0.5, "size": 3}


def test_scatter_server_renders_plot(movies_small):
    def server(input: Inputs, output: Outputs, session: Session) -> None:
        scatter_server("scatter", data=movies_small, vals=reactive.value(GOOD))

    with test_server(server) as ts:
        assert ts.make_scope("scatter").get_output("plot").status == "ok"


def test_scatter_server_reports_bad_column(movies_small):
    bad = {**GOOD, "x": "nope"}

    def server(input: Inputs, output: Outputs, session: Session) -> None:
        scatter_server("scatter", data=movies_small, vals=lambda: bad)

    with test_server(server) as ts:
        out = ts.get_output("scatter-plot")
        assert out.status == "error"
        assert "nope" in out.error
```

Notes:

* `render.plot` works in `test_server()` because it sends stand in client data (plot sizes); `.value` is the JSON the browser would get, not a `Figure`. Assert on `.status`, and test the `Figure` itself through the utility.
* Comparing a non `"ok"` value with `==` raises `ValueError`, so a broken output cannot pass by accident.
* In an `async def` test use `test_server_async()` with `async with` and `await ts.set_inputs(...)`.
* shiny also registers a `local_server` fixture, but it only loads an `app.py` beside the test file. In a package, call `test_server()` on `create_app()` or a server function instead.
* Do not call a server function directly with hand built `Inputs` or `Session` objects.

## Smoke tests

<!-- skill-test: file: tests/test_app.py -->

```python
# tests/test_app.py
from shiny import App
from shiny.testserver import test_server

from pyap.app import create_app


def test_create_app_returns_app():
    assert isinstance(create_app(), App)


def test_app_renders_plot():
    with test_server(create_app()) as ts:
        ts.set_inputs(**{
            "movies-vars-x": "critics_score",
            "movies-vars-y": "audience_score",
            "movies-vars-z": "mpaa_rating",
            "movies-vars-alpha": 0.5,
            "movies-vars-size": 3,
        })
        assert ts.is_ok
        assert ts.get_output("movies-scatter-plot").status == "ok"
```

Through the full app, ids are fully namespaced (`section-module-id`).

## End-to-end tests with Playwright

Use these for what only a browser shows: layout, widgets, client side behavior. `create_app_fixture()` starts the app in a subprocess (with `SHINY_TESTMODE=1`) and the `page` fixture comes from pytest-playwright. Point it at the root `app.py`; the path is relative to the test file.

<!-- skill-test: file: tests/e2e/test_e2e_app.py -->

```python
# tests/e2e/test_e2e_app.py
import re

import pytest
from playwright.sync_api import Page, expect
from shiny.playwright import controller
from shiny.pytest import create_app_fixture
from shiny.run import ShinyAppProc

pytestmark = pytest.mark.e2e

app = create_app_fixture("../../app.py")  # name must match the test argument


def test_plot_updates_on_input(page: Page, app: ShinyAppProc) -> None:
    page.goto(app.url)
    x = controller.InputSelect(page, "movies-vars-x")
    size = controller.InputSlider(page, "movies-vars-size")
    plot = controller.OutputPlot(page, "movies-scatter-plot")

    x.expect_selected("critics_score")
    plot.expect_img_src(re.compile(r"^data:image/png"))

    x.set("runtime")
    size.set("5")
    controller.AppTestValues(page).expect_input("movies-vars-x", "runtime")
    expect(plot.loc.locator("img")).to_be_visible()
```

Rules for controllers:

* The controller name follows the UI function: `ui.input_select` to `controller.InputSelect`, `ui.output_plot` to `controller.OutputPlot`, `ui.card` to `controller.Card`.
* Construct with the full namespaced id; drive with `.set()` or `.click()`; assert with `.expect_*()`, which waits and retries. Never use `time.sleep()`.
* Controllers read the browser DOM (display strings); `controller.AppTestValues(page)` reads server values (Python types and exports).
* Debug with `--headed`, or `--tracing retain-on-failure` then `playwright show-trace`.
* `shiny add test` is deprecated; write the test file by hand.

## Coverage

```bash
uv run pytest -m "not e2e" --cov=pyap --cov-report=term-missing
```

`test_server()` runs module code in process, so it counts toward coverage; Playwright tests run the app in a subprocess and do not. Aim for full coverage of utilities and module servers; `run()` and `__main__.py` can stay uncovered.

## CI

```yaml
# .github/workflows/test.yml (steps)
- uses: astral-sh/setup-uv@v6
- run: uv sync --locked
- run: uv run pytest -m "not e2e" --cov=pyap
- run: uv run playwright install --with-deps chromium
- run: uv run pytest -m e2e
```

## Critical rules

* Keep `test_server()` tests and Playwright tests in separate pytest runs.
* Always enter `test_server()` with `with`; an unentered session never starts.
* Keep server test fixtures function scoped so inputs do not leak between tests.
* Use full namespaced ids from outside a module, or `make_scope()`.
* Test `Figure` and DataFrame logic in utility unit tests, not through `render` outputs.
* Test tools live in `[dependency-groups] dev`, never in package dependencies.
* Set `matplotlib.use("Agg")` in `conftest.py` for headless runs.

## Common follow-up skills

* `py-structure-shiny`: the module and `create_app()` structure these tests target.
* `shiny-py-app-pkgs`: package layout and pytest configuration basics.
* `py-defensive-prog`: error paths and `req()` behavior to cover with `.status` checks.
* `py-manage-deps`: dev dependency groups for pytest and Playwright.
* `py-manage-data`: test fixtures for packaged data.
* `py-logging`: asserting log output with `caplog`.
* `py-program`: general Python testing conventions.
* `py-fun-call-stack`: map which modules a test exercises.
