# skillsync

Projects that use coding agents tend to keep their own copies of skills and agents, and these copies can drift apart. `skillsync` keeps one shared set in a Git repo and installs a pinned version in each project, so a fix reaches every project you choose.

## Overview

`skillsync` is a proof of concept for a skills hub. The hub is one Git repository that holds agent skills ([Agent Skills](https://agentskills.io/specification)) and agents ([Oracle Agent Spec](https://oracle.github.io/agent-spec/26.3.1/docs_home.html)) for many projects. Each project lists what it wants in a YAML manifest. `skillsync` installs exactly that, pinned to a hub revision and checked against policy, and records every file's SHA-256 digest in a lockfile.

The design borrows from [Argo CD](https://argo-cd.readthedocs.io/en/stable/), which keeps Kubernetes clusters in step with a Git repository. Like Argo CD, `skillsync` treats Git as the source of truth. Its manifests share the Argo CD shape (`apiVersion`, `kind`, `metadata`, `spec`), and its dashboard shows each project's sync status and health.

## Quick start

Install the tool, check the hub, and sync the example project:

```bash
uv venv --python 3.12 && source .venv/bin/activate
uv pip install -e "tools/skillsync[test,run]"   # the run extra needs Python 3.10 to 3.14
skillsync validate --hub .
pytest -q tools/skillsync/tests

cd examples/r-app-pkg
skillsync sync
skillsync status
```

To use pyenv instead of uv, see [Get started](docs/getting-started.md#with-pyenv-instead-of-uv).

## Documentation

The docs are published at <https://mjfrigaard.github.io/skillsync/>. They live in [`docs/`](docs/) and build with [Zensical](https://zensical.org/):

```bash
uv pip install zensical   # or: pip install zensical
zensical serve      # preview at http://localhost:8000
zensical build      # static site in site/
```

* [Home](docs/index.md): what the hub keeps apart, its agents, and how a sync works
* [Get started](docs/getting-started.md): install, sync, status, and the repository layout, all on your own machine
* [Manifests and policy](docs/manifests.md): `Application`, `Catalog`, `Policy`, and what `sync` refuses
* [Run on a cloud VM](docs/setup.md): AWS or Azure over SSH instead of your own machine (optional)
* [Flows](docs/flows.md): `r-test-loop`, `skillsync run`, and skills in a flow
* [MCP delivery](docs/mcp.md): serve skills over MCP with `skillsync serve`
* [Updates](docs/updates.md): `skillsync update` and the consumer workflow
* [Overlays and evals](docs/evals.md): overlays, gold sets, and `skillsync eval`
* [Dashboard](docs/dashboard.md): what runs where across repositories
* [Coding clients](docs/clients.md): render agents and skills for Copilot and Claude Code
* [Vendored skills](docs/vendor.md): pin skills from other repositories with `skillsync vendor`
* [Examples](docs/examples.md): the example project, the dashboard list, and a planned pharmaverse training site
* [References](docs/references.md): every source the docs cite
