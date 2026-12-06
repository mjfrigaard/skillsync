# Vignette markdown template

Copy this template for a new reference vignette with call stacks:

```markdown
---
title: "[Feature]: Reference"
output:
  rmarkdown::html_vignette:
    toc: true
    toc_depth: 3
vignette: >
  %\VignetteIndexEntry{[Feature]: Reference}
  %\VignetteEngine{knitr::rmarkdown}
  %\VignetteEncoding{UTF-8}
---

```{r, include = FALSE}
knitr::opts_chunk$set(
  collapse = TRUE,
  comment = "#>"
)
```

```{r setup}
library(yourpackage)
```

Technical details and reference documentation here.
