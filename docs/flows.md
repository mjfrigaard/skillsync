# Flows

Skills say what an agent knows. A flow says how agents are [orchestrated](https://github.com/resources/articles/what-is-ai-agent-orchestration): what runs, in which order, and where the checks sit between model steps. In [Agent Spec](https://oracle.github.io/agent-spec/26.3.1/agentspec/index.html), a `Flow` is a graph of nodes whose path is written in YAML before the run. Every run takes the same steps, and the graph itself is the audit record.

## The r-test-loop flow

The hub has one flow, `r/r-test-loop`. An agent writes an R function and its `testthat` tests, and a tool node runs the tests. A branch then sends any failure report back to the agent. The loop ends when the tests pass or after three failed rounds.

```mermaid
agentflow-beta TD
  flow loop["r-test-loop flow"]
    draft["draft"]@{ instruction: "Write an R function and its testthat tests from the request and the last test report." }
    test["test"]@{ instruction: "Source the code and run the tests with run_testthat." }
    passed{"Tests pass?"}
    rounds{"Three rounds failed?"}
    done_node["done"]@{ instruction: "Return the code, the tests and the passing report." }
    gave_up["gave_up"]@{ instruction: "Return the last code, tests and report." }
    skills["r-program and r-test-shiny skills"]@{ shape: refdoc }
    tools["r_test_loop_tools.py"]@{ shape: tool }
    draft --> test --> passed
    passed -- yes --> done_node
    passed -- no --> rounds
    rounds -- no --> draft
    rounds -- yes --> gave_up
    draft -.- skills
    test -.- tools
  end
```

Three files in `flows/r/` make up the flow:

* `r-test-loop.py`: builds the flow with `pyagentspec` and writes the YAML. Edit this file, not the YAML.
* `r-test-loop.agentspec.yaml`: the generated flow. The model stays a `$component_ref` named `coder`.
* `r_test_loop_tools.py`: the `run_testthat` server tool, a plain Python function that calls `Rscript`.

## Run a flow

`skillsync validate` loads each flow with `pyagentspec`, and `sync` installs the flow and its tools to `.agents/flows/`. Then `skillsync run` loads them with the [WayFlow](https://oracle.github.io/agent-spec/26.3.1/adapters/wayflow/index.html) adapter:

```bash
export CODER_ENDPOINT=http://localhost:11434/v1 CODER_MODEL=qwen2.5-coder
skillsync run r/r-test-loop -i request="Return the number of missing values in each column of a data frame"
```

`run` checks the installed flow files and the flow's skill files against `skills.lock.yaml` first, so an edited flow, tool or skill never runs. The tests start a mock model server and run the whole loop against real R, including one failed round.

## Skills in a flow

Agent Spec and WayFlow do not read `SKILL.md`. Instead, `sync` writes each agent's skills (its `metadata.skills`) into its system prompt in the installed flow. The manifest's `skillPrompt` field sets how:

| `skillPrompt` | The agent sees | Tools added |
|---|---|---|
| `catalog` (default) | each skill's name and description, as the [integration guide](https://agentskills.io/integrate-skills) suggests | `load_skill`, `read_skill_resource` |
| `preload` | the full `SKILL.md` body of each skill | none |
| `names` | skill names only, a baseline for gold set comparisons | none |

The two tools read only the flow's installed skills under `.agents/skills/`. Any other skill name or path returns an error, and no tool runs a skill's scripts.

Flows also add four refusals to the [policy checks](manifests.md#what-sync-refuses). `sync` refuses:

* a flow whose skills are not listed under `skills:`;
* a flow in a project with `delivery: mcp`;
* a `regulated` flow without `skillPrompt: preload`;
* skill text with template markers (`{{`, `{%`, `{#`), which Agent Spec would read as prompt inputs.

## Other adapters

Other adapters can load the same YAML: [LangGraph](https://oracle.github.io/agent-spec/26.3.1/adapters/langgraph/index.html), [AutoGen](https://oracle.github.io/agent-spec/26.3.1/adapters/autogen/index.html), [Microsoft Agent Framework](https://oracle.github.io/agent-spec/26.3.1/adapters/agent-framework/index.html) and [OpenAI Agents](https://oracle.github.io/agent-spec/26.3.1/adapters/openai/index.html). `run` uses WayFlow only.

Prefer a `Flow` to a [`Swarm`](https://oracle.github.io/agent-spec/26.3.1/howtoguides/howto_swarm.html) or [`ManagerWorkers`](https://oracle.github.io/agent-spec/26.3.1/howtoguides/howto_managerworkers.html). A swarm chooses its path at run time, which makes it harder to review and harder to repeat. Coding clients do not run Agent Spec flows, so a flow runs only through an adapter.
