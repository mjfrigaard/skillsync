# flows

Agent Spec `Flow` components that connect agents, model steps and tools. Each
flow in `flows/<group>/` has three files:

* `<name>.py`: builds the flow with `pyagentspec` and writes the YAML. Run it
  from the hub root after an edit: `python flows/r/r-test-loop.py`.
* `<name>.agentspec.yaml`: the generated flow. Every `llm_config` stays a
  `$component_ref` role that each project binds to a model.
* `<name_with_underscores>_tools.py` (optional): server tools as plain Python
  functions in a `TOOLS` dict. `skillsync run` registers them with the adapter.

* `<name>.gold.yaml` (optional): the gold set for `skillsync eval`. The tools
  module then defines `score(case, outputs)`.
* `<name>.scores.yaml` (optional): reviewed eval scores, one entry per model.
  A flow marked `validated` in the catalog needs one at the gold set's threshold.

Each flow also needs a `kind: flow` entry in `catalog.yaml`.
