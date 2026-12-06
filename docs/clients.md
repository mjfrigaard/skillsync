# Coding clients

`skillsync sync` installs agents as Agent Spec YAML, but coding clients do not read Agent Spec. Each client has its own file for agent instructions. Many clients do read Agent Skills (see the [client list](https://agentskills.io/clients.md)); [Claude Code](https://code.claude.com/docs/en/skills), for example, loads skills from a skills folder.

## Render for a client

`targets` in the manifest renders each agent, and each installed skill, for the clients a project uses:

```yaml
spec:
  targets: [copilot, claude]
```

| Target | Agents | Skills |
|---|---|---|
| `copilot` | [`.github/agents/<name>.agent.md`](https://code.visualstudio.com/docs/copilot/customization/custom-agents) | [`.github/skills/<name>/`](https://code.visualstudio.com/docs/copilot/customization/agent-skills) |
| `claude` | [`.claude/agents/<name>.md`](https://code.claude.com/docs/en/sub-agents) | `.claude/skills/<name>/` |

Each agent file has `name` and `description` frontmatter and a comment naming the hub file and commit. The system prompt is its body, and a closing line lists the agent's skills. The `claude` target also writes `tools` from the agent's `tools_hint`. The `copilot` target leaves `tools` out, because Copilot names its tools differently. With `delivery: mcp`, only agents are rendered, since skills come from the server.

## How sync protects client folders

Rendered files sit in folders a project may already use, so `sync` is careful with them:

* The lockfile lists every file `sync` rendered (`rendered`).
* A resync removes only those files.
* `sync` refuses to overwrite a file it did not write.
* `status` checks rendered files against their digests like any other installed file.

## What rendering loses

A rendered agent loses two things an Agent Spec agent keeps:

1. Order: the client, not a flow, decides which step comes next.
2. Model binding: the client runs its own model, so `skillsync` cannot apply the policy's provider rule.

The Agent Spec files stay installed beside the rendered ones. A framework adapter can still run the same agent with its binding.
