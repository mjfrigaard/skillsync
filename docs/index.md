# skillsync

Projects that use coding agents tend to keep their own copies of skills and agents, and these copies can drift apart. `skillsync` keeps one shared set in a Git repository and installs a pinned version in each project, so a fix reaches every project you choose.

## Overview

`skillsync` is a proof of concept for a skills hub: one Git repository that holds skills and agents for many projects. Skills use the [Agent Skills](https://agentskills.io/specification) format, and agents use [Oracle Agent Spec](https://oracle.github.io/agent-spec/26.3.1/docs_home.html). Each project lists what it wants in a YAML manifest. `skillsync` installs exactly that, pinned to a hub revision and checked against policy, and records every file's SHA-256 digest in a lockfile. A project can also skip the copy and receive its skills over [MCP](mcp.md) instead.

The design borrows from [Argo CD](https://argo-cd.readthedocs.io/en/stable/), which keeps Kubernetes clusters in step with a Git repository. Like Argo CD, `skillsync` follows [GitOps](https://opengitops.dev/): Git is the source of truth, and each project pulls a pinned revision of it. Its manifests share the Argo CD shape (`apiVersion`, `kind`, `metadata`, `spec`), and its dashboard shows each project's sync status and health.

## What the hub keeps apart

The hub separates three things, so each can change on its own:

1. Skills: what an agent knows how to do. Skills use the [Agent Skills](https://agentskills.io/specification) format (`SKILL.md`). Anthropic [published the format as an open standard](https://siliconangle.com/2025/12/18/anthropic-makes-agent-skills-open-standard/) and later [gave it to the Agentic AI Foundation](https://www.anthropic.com/news/donating-agent-skills-to-the-agentic-ai-foundation).
2. Agents: how an agent is defined. Agents are [Oracle Agent Spec 26.3.1](https://oracle.github.io/agent-spec/26.3.1/docs_home.html) YAML, with the model left as a `$component_ref` role. Oracle's Agent Spec is not [Prime Vector's Open Agent Spec](https://www.openagentspec.dev/), an unrelated project with a similar name.
3. Models: which model runs each role. A binding in the project's manifest fills each role, so only the project names a provider.

## What the hub holds

The hub holds R and Python skills and five agents. The pharmaverse skills work with [CDISC SDTM](https://www.cdisc.org/standards/foundational/sdtm) and [ADaM](https://www.cdisc.org/standards/foundational/adam) data, so the catalog marks them `regulated`.

| Agent | Language | Use for |
|---|---|---|
| `r-program` | R | General R code: style, scripts, testing, reproducibility |
| `r-shiny-app-pkg` | R | Shiny apps built as R packages |
| `r-pharmaverse` | R | ADaM datasets, TLGs and clinical Shiny apps (`regulated`) |
| `py-program` | Python | General Python code: style, scripts, testing, reproducibility |
| `py-shiny-app-pkg` | Python | Shiny for Python (Core API) apps built as Python packages |

The two Python agents mirror `r-program` and `r-shiny-app-pkg`. Most Python skills also have an R counterpart, such as `r-test-shiny` and `py-test-shiny`. Skills cite only Posit, tidyverse and pharmaverse documentation plus a few open books (see [References](references.md)). The hub also holds `skill-creator` from Anthropic and 29 Posit skills, each pinned to an upstream commit (see [Vendored skills](vendor.md)).

## How a sync works

The diagram below follows one `skillsync sync`. The hub supplies the content and the rules; the project supplies its wants and its model bindings.

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'fontFamily': 'monospace', 'darkMode':false}}}%%

flowchart TD
    subgraph HUB["<strong>Hub</strong>"]
        sk[("<code>skills/</code>")]
        ag[("<code>agents/</code>")]
        cat[("<code>catalog.yaml</code><br><code>policies/</code>")]
    end
    man[/"<code>skills.app.yaml</code><br>wants + bindings"/]
    sync("<code>skillsync sync</code><br>i. fetch revision<br>ii. enforce policy<br>iii. render<br>iv. lock")
    out[\"<code>.agents/</code><br><code>skills.lock.yaml</code>"\]
    sk --> sync
    ag --> sync
    cat --> sync
    man --> sync
    sync --> out

    style sk fill:#b3cde0,color:#000000
    style ag fill:#b3cde0,color:#000000
    style cat fill:#b3cde0,color:#000000
    style sync fill:#4CBB9D,color:#FFFFFF
    style man fill:#dfdfde,color:#000000
    style out fill:#b3cde0,color:#000000
    style HUB fill:#FFFFFF,color:#000000,stroke:#333,stroke-width:1px
```

## Where to go next

* [Get started](getting-started.md): install the tool and sync the example project on your own machine.
* [Manifests and policy](manifests.md): the three manifest kinds and what `sync` refuses.
* [Run on a cloud VM](setup.md): run `skillsync` on an AWS or Azure VM over SSH instead of your own machine (optional).
* [Flows](flows.md): run an Agent Spec flow and give its agents their skills.
* [MCP delivery](mcp.md): serve skills over MCP instead of copying them.
* [Updates](updates.md): move a project to a new hub release through a pull request.
* [Overlays and evals](evals.md): add project files to a skill and score a flow.
* [Dashboard](dashboard.md): see what runs where across repositories.
* [Coding clients](clients.md): render agents and skills for Copilot and Claude Code.
* [Vendored skills](vendor.md): pin skills from other repositories and take their updates through review.
* [Examples](examples.md): the example project, the dashboard list, and a planned pharmaverse training site.
* [References](references.md): every source these pages cite.
