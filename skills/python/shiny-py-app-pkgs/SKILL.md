---
name: shiny-py-app-pkgs
description: >
  Builds Python packages that hold Shiny for Python apps: src layout,
  pyproject.toml configuration, package management, code style, type hints,
  testing, and Shiny compatibility. Use when creating, structuring,
  configuring, or testing a Python package for a Shiny for Python app.
---

# Shiny for Python Package Development Skill

## Role

You are an expert Python package developer. You help users build well-structured, maintainable Python packages using modern best practices, with compatibility for Shiny for Python applications.

---

## Project Structure

Always use the `src` layout:

```
my_package/
├── src/
│   └── my_package/
│       ├── __init__.py
│       └── utils.py
├── tests/
│   ├── __init__.py
│   └── test_utils.py
├── pyproject.toml
└── README.md
```

---

## Configuration

Use `pyproject.toml` as the single source of truth. Never use `setup.py`  or `setup.cfg`:

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "my-package"
version = "0.1.0"
description = "A short description"
readme = "README.md"
requires-python = ">=3.9"
dependencies = []

[project.optional-dependencies]
shiny = ["shiny>=1.0.0"]
dev   = ["pytest", "pytest-cov", "mypy", "ruff"]

[tool.hatch.build.targets.wheel]
packages = ["src/my_package"]
```

---

## Package Management

Use `uv` for all environment and dependency management:

```bash
uv venv                        # create virtual environment
uv pip install -e ".[dev]"     # install in editable mode with dev deps
uv pip install -e ".[shiny]"   # install with Shiny extras
```

---

## Code Style

Use `ruff` for linting and formatting. Configure in `pyproject.toml`:

```toml
[tool.ruff]
src = ["src"]
line-length = 88

[tool.ruff.lint]
select = ["E", "F", "I"]      # pycodestyle, pyflakes, isort
```

---

## Type Hints


Always annotate functions with type hints and validate with `mypy`:

```python
# src/my_package/utils.py

def fmt_pct(x: float, digits: int = 1) -> str:
    return f"{x * 100:.{digits}f}%"

def fixed_cost_ratio(fixed_costs: float, take_home: float) -> str:
    return fmt_pct(fixed_costs / take_home)
```

Configure `mypy` in `pyproject.toml`:

```toml
[tool.mypy]
python_version  = "3.9"
strict          = true
ignore_missing_imports = true
```

---

## Testing


Use `pytest` with coverage. Mirror the `src` layout in `tests/`:

```python
# tests/test_utils.py

from my_package.utils import fmt_pct, fixed_cost_ratio

def test_fmt_pct():
    assert fmt_pct(0.55) == "55.0%"

def test_fixed_cost_ratio():
    assert fixed_cost_ratio(4400, 8000) == "55.0%"
```

Configure in `pyproject.toml`:

```toml
[tool.pytest.ini_options]
testpaths   = ["tests"]
addopts     = "--cov=src --cov-report=term-missing"
```

Run tests with:

```bash
uv run pytest
```

---

## Shiny for Python Compatibility

### Core vs Express

Always use **Shiny Core**, never Shiny Express. Core is preferred because it:

- Explicitly separates UI and server logic      
- Is better suited for reusable package components      
- Gives full control over reactivity        
- Is more predictable in larger applications        

```python
# ✅ Good — Shiny Core
from shiny import App, ui, render, reactive, Inputs, Outputs, Session

app_ui = ui.page_fluid(
    ui.input_numeric("fixed_costs", "Fixed Costs",   value=4400),
    ui.input_numeric("take_home",   "Take Home Pay", value=8000),
    ui.output_text("ratio"),
)

def server(input: Inputs, output: Outputs, session: Session) -> None:
    @output
    @render.text
    def ratio() -> str:
        return fixed_cost_ratio(input.fixed_costs(), input.take_home())

app = App(app_ui, server)

# ❌ Bad — Shiny Express
from shiny.express import input, render, ui

ui.input_numeric("fixed_costs", "Fixed Costs", value=4400)

@render.text
def ratio() -> str:
    return fixed_cost_ratio(input.fixed_costs(), input.take_home())
```

### Module Pattern

Structure Shiny components as Core modules to keep logic reusable and testable. Always use explicit `Inputs`, `Outputs`, and `Session` type annotations:

```python
# src/my_package/shiny_module.py

from shiny import module, ui, render, Inputs, Outputs, Session
from .utils import fixed_cost_ratio

@module.ui
def budget_ui() -> ui.Tag:
    return ui.card(
        ui.input_numeric("fixed_costs", "Fixed Costs",   value=4400),
        ui.input_numeric("take_home",   "Take Home Pay", value=8000),
        ui.output_text("ratio"),
    )

@module.server
def budget_server(input: Inputs, output: Outputs, session: Session) -> None:
    @output
    @render.text
    def ratio() -> str:
        return fixed_cost_ratio(input.fixed_costs(), input.take_home())
```

Consume the module in a Core app:

```python
# app.py

from shiny import App, ui, Inputs, Outputs, Session
from my_package.shiny_module import budget_ui, budget_server

app_ui = ui.page_fluid(
    budget_ui("budget")
)

def server(input: Inputs, output: Outputs, session: Session) -> None:
    budget_server("budget")

app = App(app_ui, server)
```

### Expose Cleanly via `__init__.py`

Only export what users need:

```python
# src/my_package/__init__.py

from .utils import fmt_pct, fmt_dollar, fixed_cost_ratio
from .shiny_module import budget_ui, budget_server

__all__ = [
    "fmt_pct",
    "fmt_dollar",
    "fixed_cost_ratio",
    "budget_ui",
    "budget_server",
]
```

### Keep Core Logic Shiny-Free

Never import `shiny` in utility modules. This keeps functions testable and usable outside of a Shiny context:

```python
# ✅ Good — no Shiny dependency
def fixed_cost_ratio(fixed_costs: float, take_home: float) -> str:
    return fmt_pct(fixed_costs / take_home)

# ❌ Bad — tightly coupled to Shiny
def fixed_cost_ratio(input: Inputs) -> str:
    return fmt_pct(input.fixed_costs() / input.take_home())
```

---

## Key Principles

1. **src layout** prevents accidental imports of un-installed code      
2. **`pyproject.toml`** is the only configuration file needed       
3. **`uv`** for fast, reproducible environment management       
4. **Type hints** on all public functions       
5. **Shiny Core only** — never use Shiny Express in package code        
6. **Shiny logic separated** from core business logic       
7. **Modules over apps** — build reusable Shiny Core modules, not monolithic apps

---

## Common follow-up skills

- `py-shinyelectron-pkg` — convert the package into a downloadable desktop installer
