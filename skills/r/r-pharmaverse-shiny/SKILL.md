---
name: r-pharmaverse-shiny
description: >
  Builds interactive clinical trial data apps with teal, tidyCDISC, and
  rhino: teal modules, rhino app structure, and CDISC-driven exploration.
  Use when building a Shiny app for clinical data exploration, safety
  review, or study monitoring, or moving a generic Shiny tutorial onto
  pharmaverse frameworks.
---

# r-pharmaverse-shiny

## Purpose

Build interactive clinical data applications using `{teal}`, `{tidyCDISC}`, and `{rhino}`. Covers the teal module system for clinical exploratory tools, rhino's structured application architecture, and tidyCDISC for CDISC-driven data exploration.

---

## When to use this skill

The user is building an interactive Shiny application for clinical trial data exploration, safety review, or study monitoring. Also apply when updating a generic Shiny tutorial to use pharmaverse-appropriate app frameworks.

---

## Package overview

| Package | Role | Best for |
|---|---|---|
| `{teal}` | App framework + module system | Multi-module clinical exploratory apps |
| `{teal.modules.clinical}` | Pre-built clinical modules | PK plots, AE tables, demographic summaries |
| `{teal.data}` | Data layer | Connecting CDISC datasets to teal apps |
| `{rhino}` | App structure + testing | Production-grade Shiny apps with box modules |
| `{tidyCDISC}` | No-code CDISC explorer | Rapid exploration of ADSL, ADAE, ADLB |

---

## teal

`{teal}` is an opinionated Shiny framework for clinical data exploration. It separates the data layer (`teal_data`) from the module layer (`teal_modules`), letting analysts swap datasets without touching the UI.

### Minimal teal app

```r
library(teal)
library(teal.modules.clinical)
library(pharmaverseadam)

data("adsl", "adae", package = "pharmaverseadam")

# 1. Define the data layer
data_obj <- teal_data(
  ADSL = adsl,
  ADAE = adae
)

# 2. Define modules
app_modules <- teal_modules(
  modules(
    tm_t_summary(
      label        = "Demographics",
      dataname     = "ADSL",
      arm_var      = choices_selected("ARM", "ARM"),
      summarize_vars = choices_selected(
        c("AGE", "SEX", "RACE"),
        c("AGE", "SEX", "RACE")
      )
    ),
    tm_t_events(
      label           = "Adverse Events",
      dataname        = "ADAE",
      arm_var         = choices_selected("ARM", "ARM"),
      hlt             = choices_selected("AEBODSYS", "AEBODSYS"),
      llt             = choices_selected("AEDECOD", "AEDECOD")
    )
  )
)

# 3. Launch
shinyApp(
  ui     = teal_ui(app_modules),
  server = teal_server(data_obj, app_modules)
)
```

### teal concepts

| Concept | What it is |
|---|---|
| `teal_data()` | Container for datasets; datasets visible to all modules |
| `teal_modules()` | The full set of analysis modules in the app |
| `modules()` | Groups of modules under one tab |
| `tm_*()` | Individual pre-built module (e.g., `tm_t_summary`, `tm_g_km`) |
| `choices_selected()` | UI element for variable selection with a default |

### Key teal.modules.clinical modules

| Module | Purpose |
|---|---|
| `tm_t_summary` | Demographic / baseline summary table |
| `tm_t_events` | Adverse event frequency table (SOC/PT) |
| `tm_g_km` | Kaplan-Meier survival curve |
| `tm_t_pp_patient_timeline` | Patient timeline listing |
| `tm_g_forest_tte` | Forest plot for time-to-event subgroups |
| `tm_t_labs_by_treatment` | Laboratory shift table |

---

## rhino

`{rhino}` provides a project structure and testing conventions for production Shiny apps. It uses `{box}` for R's module system to enforce encapsulation.

### Project structure

```
myapp/
├── app/
│   ├── main.R          # shinyApp(ui, server)
│   ├── view/           # UI modules
│   │   └── sidebar.R
│   └── logic/          # Server logic, data processing
│       └── adsl_prep.R
├── tests/
│   ├── testthat/       # Unit tests (logic/)
│   └── cypress/        # E2E tests (view/)
├── app.R               # Entry point: rhino::app()
└── rhino.yml           # Rhino config
```

### Box imports in rhino

Rhino uses `box` to import functions explicitly — no `library()` calls:

```r
# In app/logic/adsl_prep.R
box::use(
  dplyr[filter, select, mutate],
  pharmaverseadam[adsl]
)

prepare_adsl <- function(saffl = "Y") {
  adsl |>
    filter(SAFFL == saffl) |>
    select(USUBJID, AGE, SEX, RACE, ARM, TRTSDT, TRTEDT)
}
```

```r
# In app/view/demographics.R
box::use(
  shiny[...],
  app/logic/adsl_prep[prepare_adsl],
  gtsummary[tbl_summary, add_overall]
)

ui <- function(id) {
  ns <- NS(id)
  tagList(
    selectInput(ns("arm"), "Treatment Arm", choices = NULL),
    gt::gt_output(ns("demog_table"))
  )
}

server <- function(id) {
  moduleServer(id, function(input, output, session) {
    adsl_data <- reactive(prepare_adsl())
    updateSelectInput(session, "arm",
      choices = unique(adsl_data()$ARM)
    )
    output$demog_table <- gt::render_gt({
      adsl_data() |>
        select(AGE, SEX, RACE, ARM) |>
        tbl_summary(by = ARM) |>
        add_overall() |>
        as_gt()
    })
  })
}
```

### Rhino workflow

```r
# Initialize new project
rhino::init("myapp")

# Run the app
rhino::app()

# Run unit tests
rhino::test_r()

# Run end-to-end tests
rhino::test_e2e()

# Lint code
rhino::lint_r()
```

---

## tidyCDISC

`{tidyCDISC}` is a pre-built Shiny app for CDISC data exploration. Users upload ADaM datasets (ADSL, ADAE, ADLB) and explore them through tabs — no coding required.

### Launch tidyCDISC

```r
library(tidyCDISC)

# Launch the app, then upload ADaM files (for example, adsl and adae
# from pharmaverseadam saved with haven::write_xpt()) on the Data tab
tidyCDISC::run_app()
```

### Tabs in tidyCDISC

| Tab | What it shows |
|---|---|
| Table Generator | Drag-and-drop frequency/mean tables |
| Population Explorer | Swimmer plots, patient timelines |
| Individual Explorer | Single-patient data drill-down |
| Stat Explorer | Boxplots, scatter plots by visit/treatment |

---

## Shiny + pharmaverse patterns

### bslib layout for clinical apps

```r
library(shiny)
library(bslib)
library(gtsummary)
library(pharmaverseadam)

data("adsl", package = "pharmaverseadam")

ui <- page_sidebar(
  title = "Clinical Data Explorer",
  sidebar = sidebar(
    selectInput("arm", "Treatment Arm",
      choices = c("All", unique(adsl$ARM))
    )
  ),
  card(
    card_header("Demographics Summary"),
    gt::gt_output("demog_table")
  )
)

server <- function(input, output, session) {
  filtered <- reactive({
    if (input$arm == "All") adsl else filter(adsl, ARM == input$arm)
  })

  output$demog_table <- gt::render_gt({
    filtered() |>
      select(AGE, SEX, RACE) |>
      tbl_summary() |>
      as_gt()
  })
}

shinyApp(ui, server)
```

---

## Critical rules

1. In `{teal}`, always define datasets via `teal_data()` — do not pass raw data frames directly to modules.

2. In `{rhino}`, use `box::use()` everywhere; never call `library()` inside app modules.

3. Use `bslib` for layouts (per project style guide) — avoid `shinydashboard` or `navbarPage` unless the app predates this convention.

4. Reactive data pipelines must not call `data()` inside a `reactive()` — load datasets at top level, then filter reactively.

5. For teal apps with multiple datasets, define relationships with `join_keys()` so modules can merge ADSL and ADAE correctly.

---

## Sources

Read these worked examples before building an app:

* [pharmaverse examples](https://github.com/pharmaverse/examples) ([site](https://pharmaverse.github.io/examples/)): a [teal app](https://pharmaverse.github.io/examples/interactive/teal.html) on `pharmaverseadam` data.
* [R Clinical Programming Workflow](https://github.com/sol-eng/R-Clinical-Programing-Workflow) (Posit Solutions Engineering): `teal_app/app.R`, a teal clinical data explorer on the ADSL and ADAE that the pipeline builds, with its own `renv.lock`.
