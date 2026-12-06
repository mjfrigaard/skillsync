# Dashboard

The dashboard answers one question across many repositories: what runs where, and does it meet policy? It follows the [Argo CD web UI](https://argo-cd.readthedocs.io/en/stable/getting_started/), which shows each application's sync status and [health](https://argo-cd.readthedocs.io/en/stable/operator-manual/health/).

## Build the page

`skillsync dashboard` builds one static HTML page, so the dashboard needs no server and holds no write access. It reads `catalog.yaml` and the policies from the hub. Then it reads each project's `skills.app.yaml` and `skills.lock.yaml`, from a local folder or through the [GitHub contents API](https://docs.github.com/en/rest/repos/contents). `examples/dashboard.yaml` lists one project of each kind:

```bash
skillsync dashboard -c examples/dashboard.yaml -o dashboard.html
```

Each GitHub project links to its `skillsync update` workflow in place of a Sync button. That workflow opens the same pull request a sync would.

## Views

| View | Shows | Answers |
|---|---|---|
| Projects | One row per project: revision, delivery, sync status, policy health, counts of flows, agents and skills | Which projects are behind or out of policy? |
| Project tree | One project's flows, agents and skills, each with version, status, tier, locked files and model binding | What runs in this project, and on which model? |
| Usage | Hub items by repository, marking outdated pins | Who is affected if a skill changes? |

## The daily build

The `dashboard` workflow builds the page every morning and keeps it as a workflow artifact. It reads other private repositories with a `DASHBOARD_TOKEN` secret that has read only access to repository contents (a fine-grained token or a GitHub App).

Sync status compares each lockfile's commit with the hub. Installed files are not committed, so file drift shows only in `skillsync status`. The docs site already deploys to GitHub Pages from the `docs` workflow; publishing the dashboard there too is still open.
