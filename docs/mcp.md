# MCP delivery

File sync copies skills into each project. MCP delivery serves them instead. [SEP-2640](https://modelcontextprotocol.io/seps/2640-skills-extension) (Skills over MCP) lists skills through `skills/list` and serves each file as an MCP [resource](https://modelcontextprotocol.io/specification/latest/server/resources) (`skill://`) with its SHA-256 digest and size. Skills arrive as context, not as [MCP tools](https://modelcontextprotocol.io/specification/latest/server/tools) the model can call.

## Serve the hub

`skillsync serve` is that server. It fetches one pinned hub revision and serves, on stdio, every skill whose catalog status meets the default policy:

```bash
skillsync serve --hub https://github.com/mjfrigaard/skillsync.git --revision v0.1.0
```

## Choose MCP in a project

A project chooses MCP with `delivery: mcp` in its manifest. `sync` then copies no skill folders. Instead, it writes `.agents/skills/mcp.json`, a client config that starts `skillsync serve` at the resolved commit. The lockfile also gains a `served` map of each skill file's `skill://` URI and digest.

Both modes deliver the same bytes, so the digests match the ones file sync records. The `permissionGrants: none` rule applies to both: a skill never widens what the client may do, however it arrives. Flows still need file sync, because their skill tools read `.agents/skills/` (see [Flows](flows.md#skills-in-a-flow)).

## Verify the server in CI

Hub CI runs [`mcp-inspector --verify`](https://github.com/modelcontextprotocol/inspector/blob/main/clients/cli/README.md#skill-verification---verify) against `skillsync serve`. It checks conformance, digests, sizes and frontmatter for every skill. The first run caught a real bug: folded (`>`) descriptions lost their trailing newline, so the listing did not match the file.

## Why file sync stays the default

Few clients support Skills over MCP yet (see the [client support matrix](https://modelcontextprotocol.io/extensions/client-matrix)). Hosted services such as [skillsovermcp.com](https://www.skillsovermcp.com/) cover part of the MCP path, but they serve skills from outside the organization.
