# Examples

The `examples/` folder holds the files a project adds to use the hub. None of them is a full project; each shows the part `skillsync` reads or runs.

```
examples/
├── dashboard.yaml               # projects the dashboard reads
└── r-app-pkg/
    ├── .gitignore               # keeps .agents/ out of Git
    ├── skills.app.yaml          # the project's manifest
    └── skillsync-update.yml     # the consumer update workflow
```

## An R Shiny app-package

`examples/r-app-pkg/` stands in for an R Shiny app-package. Its manifest, `skills.app.yaml`, wants six R skills, the `r-shiny-app-pkg` agent and the `r-test-loop` flow. It binds the agent's `coder` role to an OpenAI compatible endpoint read from `${CODER_ENDPOINT}` and `${CODER_MODEL}`.

The manifest points at this hub with `source: ../..` so the example runs from a clone. In a real project, change `source` to `https://github.com/mjfrigaard/skillsync.git` and pin `revision` to a release tag. [Get started](getting-started.md#sync-the-example-project) walks through `diff`, `sync` and `status` in this folder.

The other two files complete the project:

* `.gitignore`: lists `.agents/`, because the installed files are not committed. The lockfile, `skills.lock.yaml`, is the record.
* `skillsync-update.yml`: copy it to `.github/workflows/` to move the project to new hub releases through pull requests. [Updates](updates.md) covers it.

## The dashboard list

`examples/dashboard.yaml` names the projects the [dashboard](dashboard.md) reads. It lists `r-app-pkg` twice: once as a local folder (`path`) and once through the GitHub contents API (`repo`, `dir` and `ref`). Build the page from the repository root:

```bash
skillsync dashboard -c examples/dashboard.yaml -o dashboard.html
```

## Planned: a pharmaverse R training site

The next example is a training project rather than a package. It would convert [bmrn-tutorials](https://github.com/mjfrigaard/bmrn-tutorials), a set of R Markdown exercises and slides, into a pharmaverse R training. The result is a Quarto website with a Reveal.js slide deck for each module. The tutorials use general data (stock prices, Star Wars, USADA tests). The pharmaverse skills replace that data with CDISC SDTM and ADaM data from `pharmaversesdtm` and `pharmaverseadam`.

### The manifest

A new folder, `examples/pharmaverse-training/`, would hold the manifest. It wants the `r-pharmaverse` agent and its skills, plus the plotting and writing skills:

```yaml
apiVersion: skillsync/v1
kind: Application
metadata:
  name: pharmaverse-training
spec:
  source: https://github.com/mjfrigaard/skillsync.git
  revision: main
  delivery: files
  policies: [default]
  install:
    skills: .agents/skills
    agents: .agents/agents
  skills:
    - r/r-pharmaverse-adam
    - r/r-pharmaverse-tlg
    - r/r-pharmaverse-shiny
    - r/r-program
    - r/r-ggplot2
    - shared/writing-style
  agents:
    - r/r-pharmaverse
  models:
    coder:
      type: OpenAiCompatibleConfig
      url: ${CODER_ENDPOINT}
      model_id: ${CODER_MODEL}
```

The three pharmaverse skills are `regulated` in the catalog. A training site makes no regulatory claims, but its lockfile still records which skill versions wrote each module.

### From tutorials to modules

Each group of tutorials becomes one module, with an exercise page and a slide deck:

| Tutorials | Module | Skill |
|---|---|---|
| `bk00` to `bk02` (functions, workflow, flow control) | R basics on SDTM `dm` and `ae` | `r-program` |
| `dg00` (data simulation) | Loading `pharmaversesdtm` data | `r-program` |
| `dt00` to `dt02` (manipulation, joins) | Deriving ADSL with `admiral` | `r-pharmaverse-adam` |
| `gg00` to `gg02` (data visualization) | Lab and time to event plots from ADaM | `r-ggplot2` |
| `mk00` to `mk04` (R Markdown, tables) | Demographics and adverse event tables with `gtsummary`, `gt` and `Tplyr` | `r-pharmaverse-tlg` |
| `sh00` (dashboards) | A `teal` app for safety review | `r-pharmaverse-shiny` |

`dt03` (scraping Wikipedia) has no clinical counterpart, so it would be dropped.

### Steps

1. Create the training repository and add the manifest, `.gitignore` and update workflow from `r-app-pkg`.
2. Run `skillsync sync` and confirm `skillsync status` reports `Synced`.
3. Replace `_site.yml` with a Quarto `_quarto.yml` (`project: type: website`), one folder per module, and `format: revealjs` for each module's `slides.qmd`.
4. With the `r-pharmaverse` agent, rewrite each module's exercises on the CDISC data, then build its slides from the same code.
5. Run `writing-style` over each module's prose.
6. Render the site with `quarto render` and publish it to GitHub Pages.
7. Add the project to `examples/dashboard.yaml`.

### Open questions

* Should the site replace `bmrn-tutorials` in place, or live in a new repository?
* The hub now vendors Posit's `quarto-authoring` skill, but as `draft`. Should it be reviewed and promoted to `stable` so the manifest can list `posit/quarto-authoring`, or should a hub Quarto skill be written for site layout, Reveal.js slides and the `{mermaid}` cell form?
* Should the example run as a flow, with a gold set that checks the rendered tables, or only through the agent?
