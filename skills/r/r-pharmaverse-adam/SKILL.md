---
name: r-pharmaverse-adam
description: >
  Builds CDISC-compliant ADaM datasets (ADSL, ADAE, ADTTE, ADLB) from SDTM
  data with admiral, pharmaversesdtm, and pharmaverseadam. Use when deriving or updating
  ADaM datasets, working with CDISC data in R, or replacing generic example
  data with clinical trial datasets in tutorials or reports.
---

# r-pharmaverse-adam

## Purpose

Construct CDISC-compliant ADaM datasets from SDTM source data using the `{admiral}` package and work with example clinical trial datasets from `{pharmaversesdtm}` (SDTM) and `{pharmaverseadam}` (ADaM). Covers the derivation pipeline from raw SDTM to analysis-ready datasets used in TLGs and regulatory submissions.

---

## When to use this skill

The user is building or updating ADaM datasets (ADSL, ADAE, ADTTE, ADLB, etc.), working with CDISC-formatted data in R, or needs to replace generic example data with pharma-appropriate CDISC datasets in tutorials or reports.

---

## CDISC data model

CDISC defines two main layers:

| Layer | Standard | Purpose |
|---|---|---|
| Collected | SDTM | Raw study data in standardized domains (DM, AE, EX, LB, etc.) |
| Analysis | ADaM | Derived datasets ready for statistical analysis and TLGs |

SDTM domains relevant to most analyses:

| Domain | Description | Key vars |
|---|---|---|
| DM | Demographics | USUBJID, AGE, SEX, RACE, ETHNIC |
| AE | Adverse events | AEBODSYS, AEDECOD, AESER, AESEV |
| EX | Exposure | EXSTDTM, EXENDTM, EXTRT, EXDOSE |
| LB | Lab results | LBTEST, LBORRES, LBORNRLO, LBORNRHI |
| VS | Vital signs | VSTESTCD, VSORRES |

ADaM datasets derived from these:

| Dataset | Derived from | Purpose |
|---|---|---|
| ADSL | DM + EX | Subject-level analysis, one row per subject |
| ADAE | AE + ADSL | Adverse event analysis |
| ADTTE | AE/RS/ADSL | Time-to-event analysis |
| ADLB | LB + ADSL | Laboratory data analysis |

---

## Key packages

```r
# Install
install.packages(c("admiral", "pharmaversesdtm", "pharmaverseadam", "dplyr", "lubridate"))

# Load
library(admiral)
library(pharmaversesdtm)
library(pharmaverseadam)
library(dplyr)
library(lubridate)
```

### pharmaversesdtm and pharmaverseadam

`pharmaversesdtm` provides SDTM example datasets and `pharmaverseadam` provides ADaM example datasets:

```r
# SDTM source datasets (pharmaversesdtm)
data("dm")    # Demographics
data("ae")    # Adverse events
data("ex")    # Exposure
data("lb")    # Laboratory
data("vs")    # Vital signs

# ADaM analysis datasets (pharmaverseadam)
data("adsl")  # Subject-level analysis dataset
data("adae")  # Adverse event analysis dataset
data("adtte_onco") # Time-to-event analysis dataset (oncology)
data("adlb")  # Laboratory analysis dataset
```

---

## admiral workflow

admiral follows a pipe-based derivation pattern. Each step adds one or more variables.

### Pattern

```r
adsl <- dm |>
  select(USUBJID, AGE, SEX, RACE, ETHNIC, COUNTRY) |>
  derive_vars_merged(
    dataset_add = ex,
    by_vars     = exprs(USUBJID),
    new_vars    = exprs(TRTSDTM = EXSTDTM),
    filter_add  = EXLNKID == 1
  ) |>
  derive_vars_dtm_to_dt(exprs(TRTSDTM)) |>
  derive_vars_duration(
    new_var      = TRTDURD,
    start_date   = TRTSDT,
    end_date     = TRTEDT
  )
```

### Core derivation functions

| Function | Purpose |
|---|---|
| `derive_vars_merged()` | Merge variables from a lookup dataset |
| `derive_vars_dt()` | Derive a date variable from a character ISO date |
| `derive_vars_dtm()` | Derive a datetime variable |
| `derive_vars_dtm_to_dt()` | Convert datetime to date |
| `derive_vars_duration()` | Calculate durations between two dates |
| `derive_param_tte()` | Derive time-to-event parameters (ADTTE) |
| `derive_var_trtemfl()` | Flag treatment-emergent adverse events |
| `derive_vars_joined()` | Conditional variable derivation via join |
| `derive_vars_extreme_event()` | Derive first/last-event variables |
| `filter_joined()` | Filter records using joined conditions |

### exprs() helper

`exprs()` captures unevaluated column names used in admiral functions. Always pass column name lists through `exprs()`:

```r
# Correct
derive_vars_merged(by_vars = exprs(USUBJID), new_vars = exprs(AGE, SEX))

# Wrong — will error
derive_vars_merged(by_vars = c("USUBJID"), new_vars = c("AGE", "SEX"))
```

---

## Minimal ADSL example

```r
library(admiral)
library(dplyr)

data("dm", "ex", package = "pharmaversesdtm")

adsl <- dm |>
  select(USUBJID, SUBJID, SITEID, AGE, SEX, RACE, ETHNIC, COUNTRY, ARM, ACTARM) |>
  derive_vars_merged(
    dataset_add = ex,
    by_vars     = exprs(USUBJID),
    new_vars    = exprs(TRTSDTM = EXSTDTM, TRTEADTM = EXENDTM),
    order       = exprs(EXSTDTM),
    mode        = "first",
    filter_add  = EXDOSE > 0
  ) |>
  derive_vars_dtm_to_dt(exprs(TRTSDTM, TRTEADTM)) |>
  derive_vars_duration(
    new_var    = TRTDURD,
    start_date = TRTSDT,
    end_date   = TRTEDT,
    add_one    = TRUE
  )
```

---

## Minimal ADAE example

```r
library(admiral)
library(dplyr)

data("ae", package = "pharmaversesdtm")
data("adsl", package = "pharmaverseadam")

adae <- ae |>
  derive_vars_merged(
    dataset_add = adsl,
    by_vars     = exprs(USUBJID),
    new_vars    = exprs(TRTSDT, TRTEDT, TRTDURD, ARM)
  ) |>
  derive_vars_dt(
    dtc      = AESTDTC,
    new_vars_prefix = "AST"
  ) |>
  derive_vars_dt(
    dtc      = AEENDTC,
    new_vars_prefix = "AEN"
  ) |>
  derive_var_trtemfl(
    trt_start_date = TRTSDT,
    trt_end_date   = TRTEDT,
    end_window     = 30
  )
```

---

## Using pharmaverseadam in tutorials

When replacing generic datasets (starwars, iris, mtcars) in pharma training materials, prefer:

```r
# For subject-level work (demographics, baseline)
library(pharmaverseadam)
data("adsl")   # 306 subjects, includes AGE, SEX, RACE, ARM, TRTSDT, TRTEDT

# For adverse events
data("adae")   # Includes AEBODSYS, AEDECOD, AESER, AESEV, TRTEMFL

# For lab data (continuous outcomes)
data("adlb")   # Includes PARAM, AVAL, BASE, CHG, VISITNUM

# For time-to-event
data("adtte_onco")  # Includes PARAM, AVAL (time), CNSR (censoring flag)
```

These datasets are already CDISC-formatted — no reshaping needed to demonstrate pharma analysis patterns.

---

## Critical rules

1. Always use `exprs()` when passing column names to admiral functions — bare strings will error.
2. Build ADSL first. All other ADaM datasets merge from ADSL for subject-level variables (ARM, TRTSDT, TRTEDT).
3. Derivation order matters. Date variables must exist before duration variables can be derived from them.
4. Use `pharmaversesdtm` and `pharmaverseadam` for examples, not ad-hoc CSV files — they follow CDISC naming conventions and structure.
5. Document each derivation step with a comment stating the CDISC variable name and the source (e.g., `# TRTSDT: first treatment start date from EX`).

---

## Sources

Read these worked examples before deriving a dataset. Copy their derivation order, not their file layout.

* [pharmaverse examples](https://github.com/pharmaverse/examples) ([site](https://pharmaverse.github.io/examples/)): end to end SDTM and ADaM programs. SDTM from raw data with `sdtm.oak`: [DM](https://pharmaverse.github.io/examples/sdtm/dm.html), [AE](https://pharmaverse.github.io/examples/sdtm/ae.html), [VS](https://pharmaverse.github.io/examples/sdtm/vs.html). ADaM with `admiral`: [ADSL](https://pharmaverse.github.io/examples/adam/adsl.html), [ADAE](https://pharmaverse.github.io/examples/adam/adae.html), [ADTTE](https://pharmaverse.github.io/examples/adam/adtte.html), [ADVS](https://pharmaverse.github.io/examples/adam/advs.html), [ADRS](https://pharmaverse.github.io/examples/adam/adrs.html), [ADPC](https://pharmaverse.github.io/examples/adam/adpc.html), [ADPPK](https://pharmaverse.github.io/examples/adam/adppk.html), [ADER](https://pharmaverse.github.io/examples/adam/ader.html).
* [R Clinical Programming Workflow](https://github.com/sol-eng/R-Clinical-Programing-Workflow) (Posit Solutions Engineering): one pipeline from raw DM and AE through SDTM to ADSL and ADAE, in numbered scripts (`scripts/01_sdtm_dm.R` to `scripts/04_adam_adae.R`). It applies a spec sheet with `metacore`, `metatools` and `xportr`, and writes XPT files. Its spec sheet lacks the MedDRA hierarchy variables (`AEBODSYS`, `AEDECOD`), so its AE table reads `pharmaverseadam::adae` instead.
