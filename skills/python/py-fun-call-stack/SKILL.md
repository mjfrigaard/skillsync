---
name: py-fun-call-stack
description: >
  Documents Python function call hierarchies as rich.tree.Tree call stacks
  in docstrings and package notebooks (the Python counterpart to
  lobstr::ast()). Use when showing how public functions call internal
  helpers, mapping Shiny for Python UI, server, and module relationships, or
  documenting the call tree from an entry point such as create_app() or
  run_app().
---

# py-fun-call-stack

## Purpose

Include call stacks when documenting Python functions in docstrings and package notebooks using `rich.tree.Tree`. Creates tree visualizations that show function hierarchies, module nesting, and utility function relationships — the Python equivalent of `lobstr::ast()` in R.

## Source

Mirrors: `r-fun-call-stack`  
Tools: `rich` (tree rendering), Jupyter notebooks or Quarto `.qmd` (documentation host)

---

## When to use this skill

- User needs to document function call hierarchies or dependencies in any Python package
- User needs to document Shiny for Python UI/server and module code in package notebooks
- User wants to show how public functions call internal helpers or other public functions
- User needs to show the call tree from a top-level entry point down through sub-functions
- User is building reference documentation for complex function stacks
- User is creating a `create_app()` / `run_app()` function with clear module relationships

---

## Requirements

`rich` is the only dependency. Add it under `[project.optional-dependencies]` in `pyproject.toml` so it's available for documentation but not forced on users at runtime:

```toml
[project.optional-dependencies]
docs = ["rich", "jupyter"]
```

Install for local docs work:

```bash
uv pip install -e ".[docs]"
```

`rich` is part of the standard Textual/Typer/FastAPI ecosystem and is very likely already present — check before adding.

---

## Basic syntax

`rich.tree.Tree` builds a tree node-by-node. Call `.add()` to attach children:

```python
from rich.tree import Tree
from rich import print

tree = Tree("parent_function()")
child = tree.add("child_function()")
child.add("grandchild_function()")

print(tree)
```

**Output:**

```
parent_function()
└── child_function()
    └── grandchild_function()
```

---

## Jupyter notebook cell structure

Place call stack trees in documentation notebooks as dedicated cells. Use a markdown cell above to describe the diagram:

```python
# Cell type: code
from rich.tree import Tree
from rich import print

tree = Tree("top_level_function()")
branch = tree.add("mid_level_function()")
branch.add("utility_function()")

print(tree)
```

Recommended notebook chunk pattern — use a comment header to label the tree:

```python
# --- Call stack: feature_name ---
from rich.tree import Tree
from rich import print

tree = Tree("entry_point()")
# ... build tree ...
print(tree)
```

---

## Example: Simple package with helpers

```python
from rich.tree import Tree
from rich import print

tree = Tree("process_data()")
load = tree.add("load_file()")
load.add("validate_path()")
transform = tree.add("transform()")
transform.add("clean_strings()")
transform.add("cast_types()")
tree.add("write_output()")

print(tree)
```

**Output:**

```
process_data()
├── load_file()
│   └── validate_path()
├── transform()
│   ├── clean_strings()
│   └── cast_types()
└── write_output()
```

---

## Example: Shiny for Python app with modules

For a Shiny for Python app-package with a `create_app()` entry point:

```python
from rich.tree import Tree
from rich import print

tree = Tree("create_app()")          # standalone app function
ui = tree.add("app_ui()")            # app UI function
ui.add("section_ui()")              # UI module function

server = tree.add("app_server()")   # app server function
mod = server.add("section_server()") # server module function
mod.add("utility_function()")       # utility function

print(tree)
```

**Output:**

```
create_app()
├── app_ui()
│   └── section_ui()
└── app_server()
    └── section_server()
        └── utility_function()
```

---

## Example: Multiple input/output modules

For complex apps with nested sub-modules (such as an income module):

```python
from rich.tree import Tree
from rich import print

# UI side
ui_tree = Tree("mod_income_ui()")
ui_tree.add("mod_income_wealth_inputs_ui()")
ui_tree.add("mod_income_raise_inputs_ui()")

# Server side
server_tree = Tree("mod_income_server()")
server_tree.add("mod_income_wealth_inputs_server()")
server_tree.add("mod_income_raise_inputs_server()")
outputs = server_tree.add("mod_income_raise_outputs_server()")
outputs.add("raise_invested_value()")
outputs.add("fmt_currency()")
server_tree.add("raise_invested_value()")
server_tree.add("fmt_currency()")

# Combine under a root
root = Tree("income module")
root.add(ui_tree)
root.add(server_tree)

print(root)
```

**Output:**

```
income module
├── mod_income_ui()
│   ├── mod_income_wealth_inputs_ui()
│   └── mod_income_raise_inputs_ui()
└── mod_income_server()
    ├── mod_income_wealth_inputs_server()
    ├── mod_income_raise_inputs_server()
    ├── mod_income_raise_outputs_server()
    │   ├── raise_invested_value()
    │   └── fmt_currency()
    ├── raise_invested_value()
    └── fmt_currency()
```

---

## Structure: UI and server separation

Mirror the R convention of separating UI and server sides. Build them as separate subtrees, then attach both to a common root:

```python
from rich.tree import Tree
from rich import print

root = Tree("create_app()")

# UI side
ui = root.add("app_ui()")
ui.add("inputs_ui()")
ui.add("outputs_ui()")

# Server side
server = root.add("app_server()")
inputs = server.add("inputs_server()")
inputs.add("helper_function()")
outputs = server.add("outputs_server()")
outputs.add("utility_function()")

print(root)
```

---

## Adding labels and comments

Use `rich` markup in node labels to annotate function roles:

```python
from rich.tree import Tree
from rich import print

tree = Tree("[bold]create_app()[/bold]  [dim]# entry point[/dim]")
ui = tree.add("app_ui()  [dim]# builds interface[/dim]")
ui.add("section_ui()  [dim]# UI module[/dim]")
server = tree.add("app_server()  [dim]# handles reactivity[/dim]")
mod = server.add("section_server()  [dim]# server module[/dim]")
mod.add("format_result()  [dim]# utility[/dim]")

print(tree)
```

> **Note:** Markup renders in terminal output but is stripped in notebook/Quarto plain-text output. Use plain strings when the output will be copy-pasted into docs as a verbatim block.

---

## Capturing output as plain text

To embed tree output as a static code block in Sphinx RST, Quarto, or Markdown docs:

```python
from rich.tree import Tree
from rich.console import Console
import io

tree = Tree("create_app()")
tree.add("app_ui()").add("section_ui()")
tree.add("app_server()").add("section_server()").add("utility()")

# Render to a string (no terminal colour codes)
buf = io.StringIO()
console = Console(file=buf, highlight=False, markup=False)
console.print(tree)
plain = buf.getvalue()
print(plain)
```

Paste the captured string into a fenced code block in your docs:

````markdown
```
create_app()
├── app_ui()
│   └── section_ui()
└── app_server()
    └── section_server()
        └── utility()
```
````

---

## Placement in notebooks and Quarto docs

Place call stack cells in reference documentation:

```markdown
## Call structure

Runtime call tree from the entry point through UI/server layers to utility functions:
```

Then the code cell generating the tree, followed (if needed) by a static verbatim block for non-interactive render targets.

Good placement:
- **Reference notebooks** — technical deep-dives (best)
- **How-to notebooks** — explaining implementation choices
- **Quarto `.qmd` with `jupyter: python3`** — rendered project docs

Avoid:
- Tutorial notebooks aimed at beginners (too architectural)
- API reference docstrings (use prose + `See Also` instead)

---

## Adding a call stack to docstrings

For simpler hierarchies, include a compact ASCII tree directly in the docstring under a `Notes` or `See Also` section (Google style):

```python
def process_data(path: str) -> pd.DataFrame:
    """Load, validate, and transform a data file.

    Args:
        path: Path to the input file.

    Returns:
        Cleaned DataFrame ready for analysis.

    Note:
        Call structure::

            process_data()
            ├── load_file()
            │   └── validate_path()
            ├── transform()
            └── write_output()
    """
```

For complex trees, link to the reference notebook rather than embedding:

```python
    See Also:
        Reference notebook: ``docs/reference.ipynb``
    """
```

---

## Common patterns

**Pattern 1: Pipeline (load → process → export)**

```python
root = Tree("run_pipeline()")
root.add("load_data()").add("validate_schema()")
root.add("transform_data()").add("apply_rules()")
root.add("export_results()").add("format_output()")
```

**Pattern 2: Shared utility called at multiple levels**

```python
root = Tree("create_report()")
s1 = root.add("section_one()")
s1.add("fmt_number()")          # shared utility
s2 = root.add("section_two()")
s2.add("fmt_number()")          # same utility, called again
```

**Pattern 3: Nested module tree (Shiny for Python)**

```python
root = Tree("create_app()")
ui = root.add("app_ui()")
ui.add("dashboard_ui()").add("summary_ui()")
ui.add("dashboard_ui()").add("details_ui()")
server = root.add("app_server()")
mod = server.add("dashboard_server()")
mod.add("summary_server()").add("aggregate_data()")
mod.add("details_server()").add("transform_data()")
```

---

## Inspecting real code to generate a tree

When documenting existing code, trace the call pattern from source:

1. **Identify the entry point** (e.g., `create_app()`, `run()`, `process()`)
2. **List all functions it calls directly** — these are the first-level children
3. **For each child, list what it calls** — these become grandchildren
4. **Spot shared utilities** — functions that appear in more than one branch
5. **Build the tree bottom-up**, leaves first, then attach to parents

Quick grep to find calls within a module:

```bash
grep -n "def \|    [a-z_]*(" src/mypackage/module.py | head -30
```

---

## Testing the tree before embedding

Run the tree cell interactively and verify the structure before committing it to docs:

```bash
uv run python -c "
from rich.tree import Tree
from rich import print

tree = Tree('create_app()')
# ... build ...
print(tree)
"
```

---

## Notebook template

Copy this template for a new reference notebook with a call stack section:

```python
# Cell 1 — markdown
"""
# [Feature] Reference

Technical details, inputs, outputs, and call structure.
"""

# Cell 2 — setup
import sys
sys.path.insert(0, "../src")
import mypackage

# Cell 3 — markdown
"""
## Call structure

Runtime call tree from the entry point to utility functions:
"""

# Cell 4 — call stack
from rich.tree import Tree
from rich import print

tree = Tree("entry_point()")
# build tree here...
print(tree)
```

---

## See also

- `rich` documentation: https://rich.readthedocs.io/en/latest/tree.html
- Shiny for Python modules: https://shiny.posit.co/py/docs/modules.html
- Sphinx docstring guide (Google style): https://google.github.io/styleguide/pyguide.html#38-comments-and-docstrings
- R equivalent: `r-fun-call-stack` (uses `lobstr::ast()`)
