"""Serve hub skills over MCP (SEP-2640, Skills over MCP) on stdio.

The server fetches one pinned hub revision, keeps the skills whose catalog
status meets the default policy, and answers skills/list, skills/get,
resources/list and resources/read. Every file is its own resource with a
sha256 digest and a size, so hosts can verify what they load.
"""

from __future__ import annotations

import base64
import hashlib
import json
import mimetypes
import sys
from pathlib import Path

from .hub import STATUS_ORDER, Hub, skill_frontmatter

EXTENSION = "io.modelcontextprotocol/skills"
DEFAULT_PROTOCOL = "2025-06-18"
TEXT_SUFFIXES = {".md", ".py", ".R", ".r", ".sh", ".txt", ".yaml", ".yml", ".json", ".toml", ".csv"}


class Catalog:
    """The skills one server instance serves, read once at start."""

    def __init__(self, hub: Hub, policy: str = "default"):
        catalog = hub.catalog()
        floor = STATUS_ORDER[hub.policy(policy).get("catalog", {}).get("minStatus", "draft")]
        self.files: dict[str, Path] = {}
        self.skills: dict[str, dict] = {}
        for (kind, path), item in sorted(catalog.items()):
            if kind != "skill" or STATUS_ORDER[item["status"]] < floor:
                continue
            root = hub.skill_dir(path)
            resources = []
            for f in sorted(p for p in root.rglob("*") if p.is_file()):
                uri = f"skill://{path}/{f.relative_to(root).as_posix()}"
                data = f.read_bytes()
                self.files[uri] = f
                resources.append({"uri": uri, "digest": "sha256:" + hashlib.sha256(data).hexdigest(),
                                  "size": len(data)})
            uri = f"skill://{path}/SKILL.md"
            self.skills[uri] = {"uri": uri, "frontmatter": skill_frontmatter(root), "resources": resources}

    def resource(self, uri: str) -> dict:
        f = self.files[uri]
        entry = {"uri": uri, "name": f.name, "mimeType": mime(f)}
        if f.name == "SKILL.md":
            fm = self.skills[uri]["frontmatter"]
            entry.update(name=fm["name"], description=fm["description"])
        return entry


def mime(f: Path) -> str:
    if f.suffix == ".md":
        return "text/markdown"
    return mimetypes.guess_type(f.name)[0] or ("text/plain" if f.suffix in TEXT_SUFFIXES else "application/octet-stream")


class InvalidParams(Exception):
    pass


def handle(cat: Catalog, method: str, params: dict) -> dict:
    """Answer one request. Raise InvalidParams or KeyError for bad input."""
    if method == "initialize":
        return {"protocolVersion": params.get("protocolVersion", DEFAULT_PROTOCOL),
                "capabilities": {"resources": {}, "extensions": {EXTENSION: {}}},
                "serverInfo": {"name": "skillsync-hub", "version": "0.1.0"}}
    if method == "ping":
        return {}
    if method == "skills/list":
        return {"resultType": "complete", "skills": list(cat.skills.values())}
    if method == "skills/get":
        uri = params.get("uri", "")
        if uri not in cat.skills:
            raise InvalidParams(f"not a skill this server serves: {uri}")
        return {"resultType": "complete", "skill": cat.skills[uri]}
    if method == "resources/list":
        return {"resources": [cat.resource(u) for u in cat.files]}
    if method == "resources/templates/list":
        return {"resourceTemplates": []}
    if method == "resources/read":
        uri = params.get("uri", "")
        if uri not in cat.files:
            raise InvalidParams(f"unknown resource: {uri}")
        f, entry = cat.files[uri], cat.resource(uri)
        data = f.read_bytes()
        try:
            content = {"uri": uri, "mimeType": entry["mimeType"], "text": data.decode("utf-8")}
        except UnicodeDecodeError:
            content = {"uri": uri, "mimeType": entry["mimeType"], "blob": base64.b64encode(data).decode()}
        return {"contents": [content]}
    raise LookupError(method)


def serve(cat: Catalog, stdin=sys.stdin, stdout=sys.stdout) -> None:
    """Newline-delimited JSON-RPC 2.0 on stdio, as the MCP stdio transport defines."""
    for line in stdin:
        if not line.strip():
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
            stdout.write(json.dumps(reply) + "\n")
            stdout.flush()
            continue
        if "id" not in msg:  # notification
            continue
        reply = {"jsonrpc": "2.0", "id": msg["id"]}
        try:
            reply["result"] = handle(cat, msg.get("method", ""), msg.get("params") or {})
        except InvalidParams as e:
            reply["error"] = {"code": -32602, "message": str(e)}
        except LookupError:
            reply["error"] = {"code": -32601, "message": f"method not found: {msg.get('method')}"}
        stdout.write(json.dumps(reply) + "\n")
        stdout.flush()


def main(source: str, revision: str, policy: str = "default") -> int:
    hub = Hub.fetch(source, revision)
    print(f"skillsync serve: {source} at {revision} ({hub.commit[:12]})", file=sys.stderr)
    serve(Catalog(hub, policy))
    return 0

