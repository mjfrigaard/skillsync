---
name: r-pharmaverse-tlg
description: >
  Produces clinical trial tables, listings, and graphs (TLGs) with Tplyr,
  gtsummary, gt, and tidytlg: demographics, adverse event summaries,
  efficacy summaries, and lab shift tables. Use when building summary or
  adverse event tables from clinical data, or replacing generic tutorial
  tables with regulatory-style TLG examples.
---

# r-pharmaverse-tlg

## Purpose

Produce Tables, Listings, and Graphs (TLGs) for clinical trial reporting using `{Tplyr}`, `{gtsummary}`, `{gt}`, and `{tidytlg}`. Covers demographics tables, adverse event summaries, efficacy summaries, and lab shift tables commonly required in regulatory submissions.

---

## When to use this skill

The user is building summary tables, adverse event frequencies, or demographic breakdowns from clinical trial data. Also apply when updating tutorial tables from generic datasets to pharma-appropriate TLG examples.

---

## Package overview

| Package | Best for | Output |
|---|---|---|
| `{gtsummary}` | Demographics, regression summaries, one-sided or stratified tables | gt, flextable, kable |
| `{Tplyr}` | Count/frequency tables, descriptive stats, TLG-standard layouts | tibble → gt |
| `{gt}` | Fine-grained table formatting, headers, footnotes, spanning columns | HTML, PDF, Word |
| `{tidytlg}` | Full TLG pipelines following CDISC-aligned output conventions | RTF, HTML |

---

## gtsummary

`{gtsummary}` wraps `tbl_summary()` around a data frame and handles grouping, statistics, p-values, and formatting with a consistent API.

### Demographics table (Table 14.1.1)

```r
library(gtsummary)
library(pharmaverseadam)
library(dplyr)

data("adsl", package = "pharmaverseadam")

adsl |>
  select(AGE, SEX, RACE, ETHNIC, ARM) |>
  tbl_summary(
    by         = ARM,
    statistic  = list(
      all_continuous()  ~ "{mean} ({sd})",
      all_categorical() ~ "{n} ({p}%)"
    ),
    label      = list(AGE ~ "Age (years)", SEX ~ "Sex", RACE ~ "Race")
  ) |>
  add_overall() |>
  add_p() |>
  bold_labels() |>
  modify_caption("**Table 14.1.1. Summary of Demographics**")
```

### Adverse event regression table

```r
library(gtsummary)

# Logistic regression for AE incidence
adae_flag <- adae |>
  group_by(USUBJID, ARM) |>
  summarize(any_ae = as.integer(n() > 0), .groups = "drop")

glm(any_ae ~ ARM, data = adae_flag, family = binomial) |>
  tbl_regression(exponentiate = TRUE) |>
  bold_p() |>
  modify_caption("**Logistic Regression: Any AE**")
```

### Key functions

| Function | Purpose |
|---|---|
| `tbl_summary()` | Summary statistics by group |
| `tbl_regression()` | Regression model output |
| `tbl_merge()` | Merge multiple tables side by side |
| `tbl_stack()` | Stack tables vertically |
| `add_overall()` | Add overall column |
| `add_p()` | Add p-values |
| `bold_labels()` | Bold row label text |
| `as_gt()` | Convert to gt for further formatting |

---

## Tplyr

`{Tplyr}` uses a layered table definition: define the table, add layers for each row group (count, descriptive stats, or shift), then build.

### Count table (adverse events by SOC/PT)

```r
library(Tplyr)
library(pharmaverseadam)
library(dplyr)

data("adae", "adsl", package = "pharmaverseadam")

tplyr_table(adae, ARM) |>
  set_pop_data(adsl) |>
  set_pop_treat_var(ARM) |>
  add_layer(
    group_count(vars(AEBODSYS, AEDECOD)) |>
      set_distinct_by(USUBJID) |>
      set_order_count_method("bycount") |>
      set_result_order_var(n_counts)
  ) |>
  build() |>
  arrange(desc(n_counts))
```

### Descriptive statistics (continuous)

```r
tplyr_table(adsl, ARM) |>
  add_layer(
    group_desc(AGE, by = "Age (years)") |>
      set_format_strings(
        "Mean (SD)" = f_str("xx.x (xx.x)", mean, sd),
        "Median"    = f_str("xx.x", median),
        "Min, Max"  = f_str("xx, xx", min, max)
      )
  ) |>
  build()
```

### Key functions

| Function | Purpose |
|---|---|
| `tplyr_table()` | Initialize a Tplyr table |
| `set_pop_data()` | Set population dataset (denominator) |
| `set_pop_treat_var()` | Set treatment variable |
| `add_layer()` | Add a row group layer |
| `group_count()` | Count/frequency layer |
| `group_desc()` | Descriptive statistics layer |
| `group_shift()` | Shift table layer |
| `set_distinct_by()` | Count unique subjects, not rows |
| `set_format_strings()` | Control number formatting |
| `f_str()` | Define format string for a stat |
| `build()` | Execute and return a tibble |

---

## gt

Use `{gt}` for final formatting after `{gtsummary}` or `{Tplyr}` output. Commonly applied for spanning headers, footnotes, and submission-style styling.

### Clinical table styling

```r
library(gt)
library(dplyr)

adsl |>
  count(ARM, SEX) |>
  pivot_wider(names_from = SEX, values_from = n) |>
  gt(rowname_col = "ARM") |>
  tab_header(
    title    = "Sex Distribution by Treatment Arm",
    subtitle = "ITT Population"
  ) |>
  tab_spanner(
    label   = "Sex",
    columns = c(F, M)
  ) |>
  tab_footnote(
    footnote = "ITT = Intent-to-Treat",
    locations = cells_title()
  ) |>
  cols_label(F = "Female", M = "Male") |>
  fmt_number(columns = everything(), decimals = 0)
```

### Key functions

| Function | Purpose |
|---|---|
| `gt()` | Initialize a gt table |
| `tab_header()` | Title and subtitle |
| `tab_spanner()` | Spanning column header |
| `tab_footnote()` | Add footnote |
| `cols_label()` | Rename columns |
| `fmt_number()` | Format numeric cells |
| `fmt_percent()` | Format as percentage |
| `tab_style()` | Apply CSS styling |
| `gtsave()` | Save to HTML, PDF, Word |

---

## tidytlg

`{tidytlg}` provides functions for building TLGs that mirror the structure of clinical study report outputs, with built-in handling for CDISC variable names and standard output formats.

### Frequency table with tidytlg

```r
library(tidytlg)
library(pharmaverseadam)

data("adae", package = "pharmaverseadam")

# Frequency table of adverse events
freq(
  data    = adae,
  colvar  = "ARM",
  rowvar  = "AEBODSYS",
  statlist = statlist("n (x.x%)")
)
```

---

## TLG output conventions

| Convention | What it means |
|---|---|
| Numerator / denominator | Always show `n/N (%)` not just `%` |
| Distinct subject counts | Count unique USUBJIDs, not rows — use `set_distinct_by(USUBJID)` in Tplyr or `sum(n_distinct())` |
| Treatment column order | Placebo first, then dose-ascending, then total |
| Missing data | Show `n missing` explicitly; do not silently exclude |
| Sort order | AE tables sort by descending frequency in the highest-dose arm |

---

## Critical rules

1. Always count distinct subjects (`USUBJID`), not rows, for adverse event incidence rates.
2. The denominator is the population dataset (e.g., ADSL with `SAFFL == "Y"`), not the analysis dataset — set it explicitly in Tplyr with `set_pop_data()`.
3. Column order for treatment arms: Placebo → low dose → high dose → Total.
4. Percentages are always subject-based (subjects with event / subjects in population), not event-based.
5. Use `as_gt()` to convert `{gtsummary}` output to `{gt}` before applying custom styling — do not mix `{gtsummary}` modifiers with raw `{gt}` after the conversion.

---

## Sources

Read these worked examples before building a table. They use `rtables` and `tern`, which complement the packages above.

* [pharmaverse examples](https://github.com/pharmaverse/examples) ([site](https://pharmaverse.github.io/examples/)): [demographics](https://pharmaverse.github.io/examples/tlg/demographic.html), [adverse events](https://pharmaverse.github.io/examples/tlg/adverse_events.html) and [pharmacokinetic](https://pharmaverse.github.io/examples/tlg/pharmacokinetic.html) tables built from `pharmaverseadam`.
* [R Clinical Programming Workflow](https://github.com/sol-eng/R-Clinical-Programing-Workflow) (Posit Solutions Engineering): demographics and adverse event tables with `rtables` and `tern` (`scripts/05_tlg_demographic.R`, `scripts/06_tlg_adverse_events.R`), PDF export (`scripts/07_tlg_pdf_export.R`) and supporting `ggplot2` figures (`scripts/08_tlg_plots.R`).
