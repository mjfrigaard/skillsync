---
name: py-document-pkg
description: >
  Documents functions, classes, Shiny for Python modules, and module level
  data in a Python app-package with NumPy style docstrings and type hints,
  runs the examples as doctests, builds a reference site with quartodoc or
  great-docs, and keeps __all__ in sync with the docs. Use when adding or
  fixing docstrings, documenting a module ui/server pair or a dataset,
  setting up a docs site, choosing what is public, or fixing ruff pydocstyle
  (D) errors and failing doctests.
---

# py-document-pkg

## Purpose

Document the code in a Python package that holds a Shiny for Python app. Docstrings follow the NumPy convention as Posit writes them in py-shiny: types live in the signature as type hints, and the docstring holds the summary, the sections, and runnable examples. Covers functions, classes, Shiny module pairs, module level data, the package docstring, doctests, the public API (`__all__` and leading underscores), and building a reference site with quartodoc or great-docs. The R counterpart is `r-document-pkg` (roxygen2). Package layout and `pyproject.toml` basics live in `shiny-py-app-pkgs`; this skill does not repeat them.

## Source

Posit (primary):

* py-shiny source: docstrings in `shiny/_app.py` (`App`) and `shiny/ui/_include_helpers.py` (`include_css()`, `include_js()`); the quartodoc setup in `docs/_quarto.yml` and `docs/_quartodoc-core.yml`; the `griffe>=1.3.2,<2.0.0` pin in `pyproject.toml`. Repo: https://github.com/posit-dev/py-shiny
* great-docs: https://posit-dev.github.io/great-docs/ ; quartodoc: https://machow.github.io/quartodoc/

Python practice:

* PEP 257: https://peps.python.org/pep-0257/
* numpydoc format: https://numpydoc.readthedocs.io/en/latest/format.html
* Scientific Python Development Guide: https://learn.scientific-python.org/development/
* Ruff pydocstyle rules: https://docs.astral.sh/ruff/rules/#pydocstyle-d

General practice: Research Software Engineering with Python: https://github.com/merely-useful/py-rse (documentation chapter).

## When to use this skill

* Adding or fixing docstrings on functions, classes, or Shiny modules.
* Documenting a `@module.ui` / `@module.server` pair.
* Documenting a dataset, a constant, or a loader function.
* Setting up or fixing a quartodoc or great-docs reference site.
* Deciding what is public: `__all__`, leading underscores, `__init__.py` re-exports.
* `ruff check` reports `D1xx`, `D2xx`, or `D4xx` errors, or a doctest fails in `pytest`.

## Docstring rules (PEP 257 plus NumPy)

1. Triple double quotes, even for one line.
2. First line: a one line summary in the imperative mood ending with a period ("Load the movies dataset.", not "Loads ..."). Tools show this line in indexes and tooltips.
3. Blank line, then the extended description, then sections in this order: `Parameters`, `Returns` (or `Yields`), `Raises`, `See Also`, `Notes`, `Examples`.
4. Section titles are underlined with dashes of the same length.
5. Pick one convention for the whole package and tell every tool (ruff, quartodoc, great-docs) which one.

R to Python mapping: `@title` is the summary line, `@description` is the extended description, `@param` is `Parameters`, `@return` is `Returns`, `@examples` is `Examples`, `@seealso` is `See Also`, `@export` is "in `__all__` and no leading underscore", `@noRd` is a leading underscore.

## Documenting a function

Annotate the signature and leave types out of `Parameters` (Posit style). quartodoc and great-docs fill the type column from the hints, so the type is written once and cannot drift.

<!-- skill-test: file: src/pyap/utils.py -->
```python
def fmt_pct(x: float, digits: int = 1) -> str:
    """Format a proportion as a percentage string.

    Parameters
    ----------
    x
        Proportion to format, usually between 0 and 1.
    digits
        Number of decimal places.

    Returns
    -------
    str
        `x` multiplied by 100 with a trailing ``%``.

    Raises
    ------
    ValueError
        If `x` is a string.

    See Also
    --------
    pyap.datasets.load_movies : The dataset these helpers format.

    Examples
    --------
    >>> fmt_pct(0.553)
    '55.3%'
    >>> fmt_pct(0.5, digits=0)
    '50%'
    """
    return f"{x * 100:.{digits}f}%"
```

Rules:

* Describe each argument from the caller's side: what it controls, the allowed range, what happens with missing values.
* Do not restate the default in prose unless it needs explaining; the rendered table shows it.
* If the package has no type hints, write `x : float` and `digits : int, optional` (the numpydoc standard) instead. Do not mix the two forms in one package.
* `Returns` names the type, then a description. A function that returns `None` has no `Returns` section.

## Documenting a class

The class docstring documents the constructor; do not also put a docstring on `__init__` (ruff convention `numpy` ignores `D107`). Document public attributes in an `Attributes` section and each public method with its own docstring.

```python
import pandas as pd


class MovieFilter:
    """Hold the filters a user has picked in the app.

    Parameters
    ----------
    min_year
        Earliest release year kept.

    Attributes
    ----------
    min_year : int
        Earliest release year kept.
    """

    def __init__(self, min_year: int) -> None:
        self.min_year = min_year

    def apply(self, df: pd.DataFrame) -> pd.DataFrame:
        """Return the rows of `df` released in or after `min_year`."""
        return df[df["year"] >= self.min_year]
```

## Documenting Shiny modules

`@module.ui` and `@module.server` add an `id` argument and return a wrapper without `functools.wraps`. Two consequences, both verified with shiny 1.9:

* `help(var_input_ui)` and `var_input_ui.__doc__` show nothing at run time. quartodoc, great-docs, and pdoc still read the docstring from the source.
* Listing `id` under `Parameters` makes griffe (quartodoc) warn "Parameter 'id' does not appear in the function signature".

So describe `id` in the extended description, link the pair both ways with `See Also`, and list the inputs read and outputs written in `Notes`.

```python
from shiny import Inputs, Outputs, Session, module, reactive, ui


@module.ui
def var_input_ui() -> ui.TagChild:
    """Build the variable picker UI.

    Call as ``var_input_ui(id)``. The ``@module.ui`` decorator adds the
    ``id`` argument (a namespace string shared with
    :func:`var_input_server`), so it is not in the signature.

    Returns
    -------
    shiny.ui.TagChild
        A select input (``x``) and a text output (``summary``).

    See Also
    --------
    var_input_server : Server half of this module.
    """


@module.server
def var_input_server(
    input: Inputs, output: Outputs, session: Session
) -> reactive.Calc_[str]:
    """Serve the variable picker.

    Call as ``var_input_server(id)`` with the ``id`` given to
    :func:`var_input_ui`. The ``@module.server`` decorator adds ``id``.

    Returns
    -------
    shiny.reactive.Calc_[str]
        Reactive calculation returning the selected column name.

    Notes
    -----
    Inputs read: ``x``. Outputs written: ``summary``.

    See Also
    --------
    var_input_ui : UI half of this module.
    """
```

Rules:

* Extra server arguments (a reactive dataset, a callback) go in `Parameters` as usual; only `id` is special.
* The `@reactive.calc` and `@render.*` functions defined inside a server are created per session and never reach the reference site. A short comment above each is enough.
* The top level `server(input, output, session)` function documents `input`, `output`, and `session` under `Parameters`, and names the inputs and outputs it uses.

## Documenting data and constants

Module level constants take an attribute docstring: a string literal on the line after the assignment. pdoc and griffe (quartodoc, great-docs) read it; `help()` does not.

```python
GENRES: tuple[str, ...] = ("Drama", "Comedy", "Horror")
"""Genres offered in the app's genre filter."""
```

A Python package has no lazy loaded dataset object, so document a dataset on the function that loads it. Describe every column (name, type, meaning, units) under `Returns`, and the origin under `Notes`. See `py-manage-data` for where the file lives.

<!-- skill-test: skip: fragment (no body; needs the movies data file) -->
```python
@cache
def load_movies() -> pd.DataFrame:
    """Load the movies dataset shipped with the package.

    Returns
    -------
    pandas.DataFrame
        One row per movie with columns:

        title : str
            Movie title.
        year : int
            Year of release.
        critics_score : int
            Critics score, 0 to 100.
        audience_score : int
            Audience score, 0 to 100.
        mpaa_rating : str
            MPAA rating (``G``, ``PG``, ``PG-13``, ``R``).

    Notes
    -----
    Built by ``data-raw/movies.py`` from an OMDb export.

    Examples
    --------
    >>> from pyap.datasets import load_movies
    >>> list(load_movies().columns)
    ['title', 'year', 'critics_score', 'audience_score', 'mpaa_rating']
    """
```

## Module and package docstrings

Every `.py` file starts with a module docstring (above the imports; a leading `#` comment is allowed). The docstring in `src/<pkg>/__init__.py` is the package page: a summary line plus where to look, not detail.

<!-- skill-test: file: src/pyap/__init__.py -->
```python
"""A Shiny for Python app-package for exploring movie reviews.

The app lives in `pyap.app`, its modules in `pyap.modules`, and the
helpers it calls in `pyap.utils` and `pyap.datasets`.
"""

from pyap.datasets import load_movies
from pyap.utils import fmt_pct

__all__ = ["fmt_pct", "load_movies"]
```

## Public API and `__all__`

| Want | Do |
|---|---|
| Public, importable from the package | Define it, re-export it in `__init__.py`, list it in `__all__` |
| Public, importable from its module only | List it in that module's `__all__` |
| Internal helper | Prefix with `_`; a one line docstring is enough |

Every module with public names defines `__all__`. Every name in `__all__` exists, and every public function defined in the module is in `__all__`. Start small: removing a public name later breaks users.

Note for pdoc: when `__init__.py` defines `__all__`, `pdoc pyap` documents only the names in it and drops the submodule pages. Pass the submodules explicitly (`pdoc pyap pyap.utils pyap.modules`).

## Checks

### Ruff pydocstyle

```toml
[tool.ruff.lint]
select = ["E", "F", "I", "D"]

[tool.ruff.lint.pydocstyle]
convention = "numpy"

[tool.ruff.lint.per-file-ignores]
"tests/**" = ["D"]
"data-raw/**" = ["D"]
```

`uv run ruff check .` then reports missing docstrings (`D100` module, `D103` function, `D101` class) and layout errors (`D205` no blank line after the summary, `D401` not imperative).

### Doctests in pytest

Run every `Examples` block as a test:

```toml
[tool.pytest.ini_options]
testpaths = ["tests", "src"]
addopts = "--doctest-modules"
doctest_optionflags = ["NORMALIZE_WHITESPACE", "ELLIPSIS"]
```

`--doctest-modules` imports every module under `src/`, so a module that reads a file at import time must find it from any working directory (see `py-manage-data`). Examples that open a browser or start a server go in a fenced block in the extended description, not after `>>>`.

### `__all__` stays in sync

```python
# tests/test_public_api.py
import importlib
import inspect

import pytest

MODULES = ["pyap", "pyap.datasets", "pyap.utils", "pyap.modules"]


@pytest.mark.parametrize("name", MODULES)
def test_all_matches_public_functions(name):
    mod = importlib.import_module(name)
    for attr in mod.__all__:
        assert hasattr(mod, attr), f"{name}.__all__ lists missing {attr}"
    public = {
        n
        for n, obj in vars(mod).items()
        if inspect.isfunction(obj)
        and not n.startswith("_")
        and obj.__module__ == name
    }
    missing = public - set(mod.__all__)
    assert not missing, f"not in {name}.__all__: {missing}"
```

Do not test docstrings with `inspect.getdoc()`: Shiny module functions return `None` (see above). Ruff `D103` already enforces their presence from the source.

## Building the reference site

Both Posit tools read docstrings with griffe and render with Quarto, so install Quarto first. Keep doc tools in a `docs` dependency group, never in `[project.dependencies]`.

### great-docs (least setup)

```bash
uv add --group docs great-docs
uv run great-docs init      # writes great-docs.yml, detects numpy style and __all__
uv run great-docs build     # site in great-docs/_site/
uv run great-docs preview
```

`init` lists only what `__init__.py` exports. Add module pairs and other pages by dotted path relative to the package:

```yaml
parser: numpy
dynamic: true
reference:
  - title: Data and helpers
    desc: Functions that need no Shiny session.
    contents:
      - load_movies
      - fmt_pct
  - title: Shiny modules
    desc: UI and server pairs for the app.
    contents:
      - modules.var_input_ui
      - modules.var_input_server
```

Add `great-docs/` to `.gitignore` (the build folder is regenerated). great-docs needs Python 3.11 or later.

### quartodoc (what py-shiny uses)

`docs/_quarto.yml`:

```yaml
project:
  type: website

website:
  title: pyap
  sidebar:
    - id: reference
      contents: "_sidebar.yml"

quartodoc:
  package: pyap
  parser: numpy
  dir: reference
  sidebar: _sidebar.yml
  sections:
    - title: Data and helpers
      desc: Functions that need no Shiny session.
      contents:
        - load_movies
        - fmt_pct
    - title: Shiny modules
      desc: UI and server pairs.
      contents:
        - modules.var_input_ui
        - modules.var_input_server
```

```bash
uv add --group docs quartodoc "griffe<2"
cd docs
uv run quartodoc build      # writes reference/*.qmd and _sidebar.yml
uv run quarto render        # site in docs/_site/
```

quartodoc 0.11.1 fails with griffe 2.x (`parse_numpy() got an unexpected keyword argument 'allow_section_blank_line'`); py-shiny pins `griffe>=1.3.2,<2.0.0` for the same reason. Do not install great-docs and quartodoc in the same environment: great-docs pulls griffe 2.

### pdoc (no configuration)

For a small package that needs only an API page, `uv run pdoc --docformat numpy -o site pyap pyap.utils` works without Quarto. It imports the package, so every module must import cleanly from any folder.

## Workflow

1. Add type hints to public signatures.
2. Write module docstrings, then function, class, and module pair docstrings.
3. Set `__all__` in each module and re-export the package API in `__init__.py`.
4. `uv run ruff check .` until no `D` errors remain.
5. `uv run pytest` (doctests plus the `__all__` test).
6. Build the site and read each reference page once.

## Critical rules

* One docstring convention per package, declared to ruff and to the site tool.
* Types in signatures; do not repeat them in `Parameters` unless the package has no hints.
* Every public name is in `__all__`, and every `__all__` name exists.
* Shiny modules: `id` in prose, pair linked with `See Also`, never under `Parameters`.
* `Examples` must pass as doctests; nothing in them may need a browser, network, or the project root as working directory.
* Doc tools go in a dependency group; generated site folders go in `.gitignore`.
* Pin `griffe<2` with quartodoc.

## Common follow-up skills

* `py-manage-data`: where the documented dataset lives and how it is read.
* `py-manage-deps`: dependency groups for `docs` and `dev`.
* `py-structure-shiny`: module layout and the app entry point being documented.
* `py-test-shiny`: tests beyond doctests.
* `py-fun-call-stack`: call trees for the reference site.
* `py-program`: general Python conventions.
* `shiny-py-app-pkgs`: package layout and `pyproject.toml` basics.
