---
name: r-fun-call-stack
description: >
  Documents R function call hierarchies as lobstr::ast() call stacks in
  roxygen2 and package vignettes. Use when showing how exported functions
  call internal helpers, mapping Shiny UI, server, and module nesting,
  documenting a launch_app() call tree, or building reference docs for
  complex function stacks in any R package.
---

# r-fun-call-stack

## Purpose

Include call stacks when documenting R functions in `roxygen2` and package vignettes using `lobstr::ast()`. Creates abstract syntax tree visualizations that show function hierarchies, module nesting, and utility function relationships.

## When to use this skill

- User needs to document Shiny UI/server and module code in package vignettes
- User asks to document function call hierarchies or dependencies in any R package
- User wants to show how exported functions call internal helpers or other exported functions
- User wants to create a `launch_app()` function with clear module relationships
- User needs to show the runtime call tree from master module down through sub-modules
- User is building reference documentation for complex function stacks
- User is documenting a regular R package (not just a Shiny app-package)

---

## Requirements

Confirm the `lobstr` package is installed and listed in dependencies:

```r
# Check installation
library(lobstr)

# Add to DESCRIPTION if missing
usethis::use_package("lobstr", type = "Suggests")
```

The `lobstr` package should be in `Suggests:` (not `Imports:`) since it's only needed for documentation vignettes, not runtime code.

---

## Basic syntax

The `lobstr::ast()` function takes a call expression and visualizes its syntax tree:

```r
library(lobstr)

lobstr::ast(
  function_name(
    arg1(),
    arg2(
      nested_function()
    )
  )
)
```

This generates a tree visualization showing the call hierarchy.

---

## Vignette code blocks

Include AST visualizations in `.Rmd` or `.qmd` vignettes as code blocks with output. Use these chunk options:

```markdown
```{r ast-name, comment = "", message = FALSE, echo = FALSE, eval = FALSE}
library(lobstr)
lobstr::ast(
  # your call stack here
)
```
```

**Chunk options:**
- `comment = ""` — suppresses `#>` prefixes in output
- `message = FALSE` — hides library loading messages  
- `echo = FALSE` — hides the code, shows only the tree output
- `eval = FALSE` — prevents execution (the tree is shown as a verbatim code example, not evaluated)

---

## Example: Simple Shiny app with modules

Below is an example of a Shiny application with a standalone `launch_app()` function, app UI/server functions, and module functions:

```markdown
```{r ast-app, comment = "", message = FALSE, echo = FALSE, eval = FALSE}
library(lobstr)
lobstr::ast(
  c(
    launch_app(
      app_ui(
        mod_section_ui()
      ),
      app_server(
        mod_section_server(
          utility_function()
        )
      )
    )
  )
)
```
```

**Output:**

```verbatim
█─launch_app
├─█─app_ui
│ └─█─mod_section_ui
└─█─app_server
  └─█─mod_section_server
    └─█─utility_function
```

---

## Example: Multiple input/output modules (real-world)

For complex apps with nested sub-modules (such as an income module), show the full hierarchy:

```markdown
```{r ast-income, comment = "", message = FALSE, echo = FALSE, eval = FALSE}
library(lobstr)
lobstr::ast(
  c(
    mod_income_ui(
      mod_income_wealth_formula_inputs_ui(),
      mod_income_raise_invested_value_inputs_ui()
    ),
    mod_income_server(
      mod_income_wealth_formula_inputs_server(),
      mod_income_raise_invested_value_inputs_server(),
      mod_income_raise_invested_value_outputs_server(
        raise_invested_value(),
        fmt_dollar()
      ),
      raise_invested_value(),
      fmt_dollar()
    )
  )
)
```
```

**Output:**

```verbatim
├─█─mod_income_ui
│ ├─█─mod_income_wealth_formula_inputs_ui
│ └─█─mod_income_raise_invested_value_inputs_ui
└─█─mod_income_server
  ├─█─mod_income_wealth_formula_inputs_server
  ├─█─mod_income_raise_invested_value_inputs_server
  ├─█─mod_income_raise_invested_value_outputs_server
  │ ├─█─raise_invested_value
  │ └─█─fmt_dollar
  ├─█─raise_invested_value
  └─█─fmt_dollar
```

---

## Structure: UI and server separation

Always separate UI and server sides in your AST. The top-level `c()` combines them:

```r
lobstr::ast(
  c(
    # UI side: build the interface
    mod_app_ui(
      mod_inputs_ui(),
      mod_outputs_ui()
    ),
    # Server side: handle reactivity and logic
    mod_app_server(
      mod_inputs_server(
        helper_function()
      ),
      mod_outputs_server(
        utility_function()
      )
    )
  )
)
```

**Pattern:**
- **UI functions** appear on the left side, showing UI module nesting
- **Server functions** appear on the right side, showing data flow and reactivity
- **Utility functions** (formatters, calculators, helpers) appear nested where they're called

---

## Comments in AST

Add helpful comments above function calls to clarify their purpose:

```r
lobstr::ast(
  c(
    launch_app(  # standalone app function
      app_ui(    # app UI function
        mod_income_ui()  # main income module UI
      ),
      app_server(  # app server function
        mod_income_server(  # main income module server
          raise_invested_value(),  # utility: calculate raise value
          fmt_dollar()  # utility: format currency
        )
      )
    )
  )
)
```

Comments help readers understand:
- The role of each function (standalone, module, utility)
- What data flows between layers
- Which functions are external dependencies vs. internal helpers

---

## Placement in vignettes

Place AST blocks in reference documentation sections:

```markdown
## Module call structure

Runtime call tree from the master module down through input/output 
sub-modules to the utility functions:

```{r ast-example, comment = "", message = FALSE, echo = FALSE, eval = FALSE}
# your ast() here
```

```verbatim
# tree output here
```
```

Good placement:
- **Reference vignettes** — detailed technical docs (best)
- **How-to vignettes** — explaining implementation details
- **Explanation vignettes** — showing system architecture

Avoid:
- Tutorial or introductory vignettes (too technical)
- Code walkthrough comments (use vignettes instead)

---

## Using AST in roxygen2 comments

You can also include call stacks in roxygen2 `@examples` sections, though vignettes are preferred for complex trees:

```r
#' Launch the Shiny application
#'
#' @description
#' Starts the Shiny application for personal finance management.
#'
#' @examples
#' \dontrun{
#' launch_app()
#' }
#'
#' @family app-functions
#'
#' @export
launch_app <- function(onStart = NULL, options = list(), enableBookmarking = "url") {
  # implementation
}
```

For AST visualizations in roxygen2, prefer:
- A reference vignette (`vignettes/pkg-reference.Rmd`) listing all function relationships
- Links from roxygen2 to the vignette: `@seealso vignette("pkg-reference")`

---

## Inspecting real code to generate AST

When documenting existing code, extract the call pattern from actual modules:

1. **Identify the master module** (e.g., `mod_income_ui()` and `mod_income_server()`)
2. **List all sub-modules called** from the master (inputs, outputs)
3. **List utility functions called** within sub-modules (formatters, calculators)
4. **Nest them in the correct order** — functions appear in the AST in the order they're called

Example:

```r
# Real code: mod_income_server() calls multiple functions in sequence
mod_income_server <- function(id) {
  shiny::moduleServer(id, function(input, output, session) {
    
    # Call 1: inputs server
    mod_income_wealth_formula_inputs_server("wealth_formula")
    
    # Call 2: raises inputs server
    mod_income_raise_invested_value_inputs_server("raises_inputs")
    
    # Call 3: outputs server (calls utility)
    mod_income_raise_invested_value_outputs_server(
      "raises_outputs",
      raise_invested_value(),  # utility function
      fmt_dollar()  # utility function
    )
    
    # Call 4 & 5: utilities used in server logic
    raise_invested_value()
    fmt_dollar()
  })
}

# AST reflects this call order
lobstr::ast(
  c(
    mod_income_server(
      mod_income_wealth_formula_inputs_server(),
      mod_income_raise_invested_value_inputs_server(),
      mod_income_raise_invested_value_outputs_server(
        raise_invested_value(),
        fmt_dollar()
      ),
      raise_invested_value(),
      fmt_dollar()
    )
  )
)
```

---

## Common patterns

Read [references/common-patterns.md](references/common-patterns.md) when the call stack you are drawing matches a common shape (a dual-tab module with shared utilities, an input to processing to output pipeline, or a nested sub-module tree) and you want a worked pattern to copy.

## Testing and validation

Before finalizing an AST in a vignette:

1. **Check actual module dependencies** — grep the module files to confirm what functions are actually called:
   ```bash
   grep -n "raise_invested_value\|fmt_dollar" R/mod_income_server.R
   ```

2. **Run the AST code interactively** to verify the tree renders correctly:
   ```r
   library(lobstr)
   lobstr::ast(
     # your call here
   )
   ```

3. **Render the vignette** to confirm output displays cleanly:
   ```r
   devtools::build_vignettes()
   ```

4. **Check for typos** — function names in the AST must exactly match exported functions (or internal functions if intentionally showing those)

---

## Vignette markdown template

Read [references/vignette-template.md](references/vignette-template.md) when you are adding a call stack section to a vignette and need the full Markdown scaffold.

## Module call structure

Runtime call tree from the master module down through sub-modules:

```{r ast-feature, comment = "", message = FALSE, echo = FALSE, eval = FALSE}
library(lobstr)
lobstr::ast(
  c(
    mod_feature_ui(
      # UI modules
    ),
    mod_feature_server(
      # Server modules and utilities
    )
  )
)
```

```verbatim
# Rendered tree here
```
```

---

## See also

- `lobstr` documentation: https://lobstr.r-lib.org/
- Shiny module documentation: https://shiny.posit.co/r/articles/improve/modules/
- R Markdown vignette guide: https://r-pkgs.org/vignettes.html
