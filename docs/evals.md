# Overlays and evals

A project needs a way to trust a hub skill on its own work. Three pieces provide it: overlays, gold sets, and the `skillsync eval` harness.

## Overlays

Overlays add project files to a hub skill at sync time. Name a folder in the manifest (`overlays: overlays`) and mirror the skill path inside it:

```
overlays/r/r-program/references/study-conventions.md
  -> .agents/skills/r-program/references/study-conventions.md
```

The hub copy stays the same for every project. The lockfile records the overlay files with the rest, so `status` catches an edited overlay too.

An overlay may add files but never replace one. `sync` refuses an overlay file whose path exists in the hub skill, because a replaced file hides a hub change from review. It also refuses an overlay for a skill the project does not install.

## Gold sets

A gold set pairs inputs with approved checks for one flow. `flows/r/r-test-loop.gold.yaml` holds three function requests and a `threshold` of 0.8. Each request comes with approved `testthat` tests (`accept`) that the flow's code must pass. The flow's tools module defines `score(case, outputs)`, so each flow decides what passing means.

## The eval harness

`skillsync eval` runs the installed flow on every case and scores it. It exits `1` below the threshold:

```bash
skillsync eval r/r-test-loop --record scores.yaml
```

`--record` merges the score into a YAML file under the model's id, with the hub commit and the date. A reviewer copies a run's scores into the hub as `flows/r/r-test-loop.scores.yaml` through a pull request. A model change counts as a release and reruns the gold set.

Agent Spec has its own [evaluation module](https://oracle.github.io/agent-spec/26.3.1/howtoguides/howto_evaluation.html). `eval` stays smaller and calls the flow's own scoring.

## What validated means

Together, these pieces define `validated` in the catalog. `skillsync validate` rejects a flow marked `validated` unless it has a gold set and a recorded score at its threshold. The hub's pull requests supply a reviewed change history.

For `regulated` items, the run log and the lockfile together supply the audit trail that [21 CFR Part 11](https://www.ecfr.gov/current/title-21/chapter-I/subchapter-A/part-11) expects for electronic records. The gold set has no recorded score yet, because hub CI has no model to run it against. Until it does, `r-test-loop` stays `stable`.
