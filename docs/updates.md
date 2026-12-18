# Updates

`skillsync update` moves a project to the newest hub release and stops at a pull request, so a person still decides. It finds release tags (`vX.Y.Z`) newer than the pinned one and keeps those the manifest's optional range allows. Then it checks the newest against policy before it touches anything:

```yaml
spec:
  revision: v0.1.0
  updates:
    range: ">=0.1,<1"   # never jump to v1.0.0 on its own
```

## From release to pull request

The diagram below follows one hub release through a consumer project:

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'fontFamily': 'monospace', 'darkMode':false}}}%%

flowchart TD
    tag(["Hub release<br>tag <code>v0.2.0</code>"]) --> ci("Consumer CI runs<br><code>skillsync update</code>")
    ci --> ok{"Policy passes?"}
    ok -->|"no"| issue("Open an issue<br>with the policy errors")
    ok -->|"yes"| pr("Open a pull request<br>diff and policy result")
    pr --> review{"Reviewer approves?"}
    review -->|"yes"| merge(["Merged:<br>new lockfile"])
    review -->|"no"| stay(["Project stays<br>on its pinned revision"])

    style tag fill:#dfdfde,color:#000000
    style ci fill:#4CBB9D,color:#FFFFFF
    style pr fill:#4CBB9D,color:#FFFFFF
    style issue fill:#FFFFFF,color:#000000,stroke:#333
    style merge fill:#b3cde0,color:#000000
    style stay fill:#FFFFFF,color:#000000,stroke:#333
```

When the policy check passes, `update` rewrites `revision:` in the manifest and syncs. It also writes a Markdown summary of added, changed and removed files (`--summary FILE`). When the check fails, `update` changes nothing and exits `1`, and the summary lists the policy errors.

A pinned branch such as `main` has no releases to move between. For a branch, `status` reports `OutOfSync` instead.

## The consumer workflow

`examples/r-app-pkg/skillsync-update.yml` is the consumer side; copy it into a project's `.github/workflows/`. It runs weekly, by hand, or on a `skillsync-release` [`repository_dispatch`](https://docs.github.com/en/rest/repos/repos#create-a-repository-dispatch-event) event from the hub. Supporting both triggers means a project need not depend on the hub knowing about it.

A passing update opens a pull request with the summary as its body. A release that breaks policy opens an issue instead. The project's own CI then runs its tests on the pull request, and the workflow never merges.

The hub repository is public, so the workflow installs `skillsync` from GitHub with `uv tool install` and needs no token. A hub kept in a private repository needs a read only token, passed to `git` before the install.
