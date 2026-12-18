# Vendored skills

Some of the hub's skills are written elsewhere: `skill-creator` comes from [anthropics/skills](https://github.com/anthropics/skills), and 29 skills come from [posit-dev/skills](https://github.com/posit-dev/skills). Copying a skill folder is easy. Keeping the copy current is not.

[Seddik (2026)](https://arxiv.org/abs/2610.11169) traced every `SKILL.md` copied between public GitHub repositories ([data and viewer](https://github.com/FahdSeddik/Skill-Constellations)). Only 20.9% of copies take a later edit from their source. Copies that change gain command execution more often than they lose it, mostly by picking up another copy's version. The paper's advice is to distribute versioned references, not copies, and to update the copies you rely on.

`skillsync vendor` follows that advice. Each vendored skill is pinned to one upstream commit, records where it came from, and cannot be edited in place.

## Vendor a skill

Pass the skill folder's GitHub URL and the hub group to put it in. Run it from the hub's root:

```bash
skillsync vendor https://github.com/posit-dev/skills/tree/main/quarto/quarto-authoring --group posit
```

The command resolves `main` to a commit, copies the folder at that commit to `skills/posit/quarto-authoring/`, and adds a catalog entry. It refuses a folder whose `SKILL.md` has no frontmatter, whose `name` differs from the folder, or whose repository has no license. When the skill folder has no license of its own, the repository's license is copied in as `LICENSE.upstream`. The license then travels with the skill into every project.

## The catalog entry

The catalog entry carries the usual fields plus an `upstream` record:

```yaml
- kind: skill
  path: anthropic/skill-creator
  version: 0.1.0
  owner: anthropics
  status: draft
  tier: standard
  upstream:
    repo: https://github.com/anthropics/skills
    ref: main
    path: skills/skill-creator
    commit: c82f95bc9d46711013adb11f692bcd915f559ce0
    license: Apache-2.0
    digest: b016b0011ee9cee8ba46dfed19ccde8f1d8e0ea6edc60ea90b3962d35e8b013a
```

A vendored skill starts as `draft`. The default policy installs only `stable` skills, so no project receives the skill until someone reads it and promotes it in `catalog.yaml`. That review is the gate the paper finds missing when skills spread by copying.

## Keep copies identical

`digest` is one SHA-256 over every file in the folder (except `LICENSE.upstream`). `skillsync validate` recomputes it and fails when the folder differs:

```
skill posit/quarto-authoring: differs from upstream 2cacc6651c71; change it upstream and run skillsync vendor --update, or add an overlay
```

A fix belongs upstream, where every copy can take it. A change only one project needs goes in an [overlay](evals.md), which adds files to a skill without replacing any.

## Take upstream changes

`--check` lists the upstream commits that touched each vendored skill since its pinned commit. `--update` also copies the new commit, raises the minor version and resets the status to `draft`:

```bash
skillsync vendor --check --hub .
skillsync vendor --update --hub . --summary summary.md
```

The `vendor` workflow runs `--update` every Monday and opens a pull request with the summary as its body. A reviewer reads the diff, promotes each skill back to `stable`, and merges. The workflow never merges. For it to open pull requests, allow GitHub Actions to create them in the repository's Actions settings.

## Skills left out: `allowed-tools`

Two Posit skills are not vendored: `ggsql` and `create-release-checklist`. Their frontmatter sets `allowed-tools`, which grants the agent tools without asking. The default policy has `permissionGrants: none`, so `sync` would refuse them in every project, and a project policy may tighten the default but never loosen it. `skillsync vendor` therefore refuses them when it copies.

Two ways to bring them in remain open:

* Change the hub's default policy to allow named grants, so a reviewer approves each tool.
* Ask upstream for versions without `allowed-tools`, and vendor those.

## Tools a skill names

The paper also finds skills that name tools only one client provides. `skill-creator` spawns subagents and reads their token counts, which Claude Code offers and other clients may not. `skillsync` does not check this yet; the [coding clients](clients.md) page lists what each target receives.
