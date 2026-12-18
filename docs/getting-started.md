# Get started

This page installs `skillsync`, checks the hub, and syncs the example project in `examples/r-app-pkg/`. Every step runs on your own machine; you need Python, `git` and a clone of this repository, but no cloud account or SSH. To run on an AWS or Azure VM instead, see [Run on a cloud VM](setup.md).

## Install and check the hub

Create a virtual environment with [uv](https://docs.astral.sh/uv/), install the tool with its test and run extras, then validate the hub and run the tests:

```bash
uv venv --python 3.12
source .venv/bin/activate
uv pip install -e "tools/skillsync[test,run]"
skillsync validate --hub .        # catalog, schemas, SKILL.md frontmatter, Agent Spec load
pytest -q tools/skillsync/tests   # sync, status, drift, policy, flows, MCP, update, eval, render
```

The `run` extra needs Python 3.10 to 3.14, because `wayflowcore` 26.3 does not install on 3.15. The core commands (`validate`, `sync`, `status`, `diff`) have no upper limit. The `agentspec` extra installs only `pyagentspec`, the [Agent Spec Python SDK](https://oracle.github.io/agent-spec/26.3.1/installation.html). Without it, `validate` skips the Agent Spec load check.

### With pyenv instead of uv

If you manage Python with [pyenv](https://github.com/pyenv/pyenv), build the same environment with `venv` and `pip`:

```bash
pyenv install 3.12
pyenv shell 3.12
python -m venv .venv
source .venv/bin/activate
pip install -e "tools/skillsync[test,run]"
```

The validate and test commands above are the same either way.

`validate` checks only the frontmatter fields `skillsync` needs. The reference validator, [`skills-ref validate`](https://github.com/agentskills/agentskills/tree/main/skills-ref), checks the full Agent Skills format and could run beside it in CI.

## Sync the example project

The example manifest wants six R skills, one agent and one flow. Run these commands in its folder:

```bash
cd examples/r-app-pkg
skillsync diff                    # what a sync would install
skillsync sync                    # install into .agents/ and write skills.lock.yaml
skillsync status                  # Synced, OutOfSync or Drifted
```

`sync` copies each skill to `.agents/skills/<name>/` and each agent spec to `.agents/agents/`. It also writes `.agents/agents/components.yaml`, the Agent Spec component registry that maps each role to the project's model binding. Agent Spec calls this [disaggregated configuration](https://oracle.github.io/agent-spec/26.3.1/howtoguides/howto_disaggregated_config.html). Endpoints and model names stay as `${VARS}` and are read from the environment at run time.

## Read the sync status

`status` compares the project with its lockfile and the hub. It reports one of three states:

* `Synced`: every installed file matches the lockfile, and the pinned revision still resolves to the locked commit.
* `Drifted`: an installed file no longer matches its digest, or an install folder holds a file the lockfile does not list.
* `OutOfSync`: there is no lockfile, the pinned revision now resolves to a different commit, or the manifest now asks for different files.

## Run, score and serve

The remaining commands work on flows and MCP delivery, which have their own pages:

```bash
skillsync run r/r-test-loop -i request="..."   # run a flow (needs a model binding)
skillsync eval r/r-test-loop                   # score the flow against its gold set
skillsync serve --hub ../.. --revision main    # serve the hub's skills over MCP
```

See [Flows](flows.md), [Overlays and evals](evals.md) and [MCP delivery](mcp.md).

## Repository layout

The hub's folders map to the three things it keeps apart, plus the tool and its examples:

```
skillsync/
├── skills/                  # Agent Skills folders: SKILL.md, scripts/, references/
│   ├── r/                   # 16 R skills (packages, Shiny, testing, ggplot2, pharmaverse)
│   ├── python/              # 11 Python and Shiny for Python skills
│   ├── shared/              # shell-style, writing-style
│   ├── anthropic/           # skill-creator (vendored)
│   └── posit/               # 29 Posit skills (vendored)
├── agents/                  # Agent Spec Agent components (llm_config is a $component_ref)
│   ├── r/                   # r-program, r-shiny-app-pkg, r-pharmaverse (role: coder)
│   └── python/              # py-program, py-shiny-app-pkg (role: coder)
├── flows/                   # Agent Spec flows, generators, server tools and gold sets
├── policies/
│   └── default.policy.yaml  # providers, minimum catalog status, no permission grants
├── catalog.yaml             # every skill and agent: version, owner, status, tier
├── schemas/                 # JSON Schema for Application, Catalog and Policy
├── tools/skillsync/         # the sync tool (Python package) and its tests
├── docs/                    # these pages (Zensical)
├── zensical.toml            # docs site configuration
├── examples/
│   ├── r-app-pkg/           # a sample project manifest and consumer update workflow
│   └── dashboard.yaml       # projects the dashboard reads
└── .github/workflows/       # validate and docs (push, pull request; docs deploys to Pages) and dashboard (daily), vendor (weekly)
```
