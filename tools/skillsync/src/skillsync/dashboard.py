"""Build the read only dashboard: one static HTML page from the hub and its projects.

The page answers three questions:

* Projects: which projects are behind or out of policy?
* Project tree: what runs in each project, and on which model?
* Usage: who is affected if a hub item changes?

It reads the hub catalog and policies, then each project's skills.app.yaml and
skills.lock.yaml from a local folder or through the GitHub contents API. It
never writes to a repository.
"""

from __future__ import annotations

import html
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import yaml

from .hub import Hub, enforce, llm_roles, load_yaml

LOCK = "skills.lock.yaml"
MANIFEST = "skills.app.yaml"


def github_file(repo: str, path: str, ref: str) -> str | None:
    """Read one file through the GitHub contents API; None when it does not exist."""
    url = f"https://api.github.com/repos/{repo}/contents/{path}?ref={ref}"
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github.raw+json",
                                               "X-GitHub-Api-Version": "2022-11-28"})
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read().decode()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def read_project(entry: dict, base: Path) -> tuple[dict, dict | None]:
    """Return (manifest, lockfile or None) for one dashboard entry."""
    if "repo" in entry:
        d = entry.get("dir", ".").strip("/")
        prefix = "" if d in ("", ".") else d + "/"
        ref = entry.get("ref", "main")
        man = github_file(entry["repo"], prefix + MANIFEST, ref)
        if man is None:
            raise FileNotFoundError(f"{entry['repo']}: no {prefix}{MANIFEST} at {ref}")
        lock = github_file(entry["repo"], prefix + LOCK, ref)
        return yaml.safe_load(man), yaml.safe_load(lock) if lock else None
    folder = (base / entry["path"]).resolve()
    lock = folder / LOCK
    return load_yaml(folder / MANIFEST), load_yaml(lock) if lock.exists() else None


def collect(config: dict, base: Path) -> dict:
    """Gather every row the page shows."""
    source = config["hub"]["source"]
    if "://" not in source and not source.startswith("git@"):
        source = str((base / source).resolve())
    head = Hub.fetch(source, config["hub"].get("revision", "main"))
    catalog = head.catalog()
    projects = []
    for entry in config["projects"]:
        doc, lock = read_project(entry, base)
        app = doc["spec"]
        try:
            pinned = Hub.fetch(source, app["revision"])
            errors = enforce(pinned, app)
        except Exception as e:  # an unknown tag or a broken manifest is a finding, not a crash
            pinned, errors = None, [f"cannot resolve {app['revision']}: {e}"]
        if lock is None:
            sync = "Never synced"
        elif pinned is None or lock["commit"] != pinned.commit:
            sync = "OutOfSync"
        else:
            sync = "Synced"
        roles = {}
        for kind, key, f in (("agent", "agents", "agent_file"), ("flow", "flows", "flow_file")):
            for p in app.get(key, []):
                file = getattr(head, f)(p)
                roles[(kind, p)] = sorted(llm_roles(load_yaml(file))) if file.exists() else []
        projects.append({
            "name": entry.get("name") or doc["metadata"]["name"],
            "repo": entry.get("repo"), "app": app, "lock": lock, "sync": sync, "errors": errors,
            "behind": lock is not None and lock["commit"] != head.commit, "roles": roles,
        })
    return {"hub": config["hub"], "head": head.commit, "catalog": catalog, "projects": projects}


def _st(ok: bool | None, text: str) -> str:
    cls = "ok" if ok else ("warn" if ok is None else "bad")
    return f'<span class="st {cls}"><span class="dot"></span>{html.escape(text)}</span>'


def render_html(data: dict) -> str:
    e = html.escape
    hub = data["hub"]
    rows = []
    for p in data["projects"]:
        app = p["app"]
        policy = _st(not p["errors"], "Healthy" if not p["errors"] else f"{len(p['errors'])} violations")
        sync_ok = {"Synced": True, "OutOfSync": False}.get(p["sync"])
        update = (f'<a class="btn" href="https://github.com/{e(p["repo"])}/actions/workflows/skillsync-update.yml">'
                  "Update workflow</a>") if p["repo"] else ""
        rows.append(
            f'<tr><td><a href="#p-{e(p["name"])}">{e(p["name"])}</a></td><td>{e(app["revision"])}</td>'
            f'<td><span class="tag {e(app.get("delivery", "files"))}">{e(app.get("delivery", "files"))}</span></td>'
            f"<td>{_st(sync_ok, p['sync'])}</td><td>{policy}</td>"
            f'<td class="c">{len(app.get("flows", []))}</td><td class="c">{len(app.get("agents", []))}</td>'
            f'<td class="c">{len(app.get("skills", []))}</td>'
            f'<td>{"behind hub" if p["behind"] else ""}</td><td>{update}</td></tr>')
    trees = []
    for p in data["projects"]:
        app, lock = p["app"], p["lock"] or {}
        files = lock.get("files", {})
        items = []
        for kind, key in (("flow", "flows"), ("agent", "agents"), ("skill", "skills")):
            for path in app.get(key, []):
                meta = data["catalog"].get((kind, path), {})
                name = path.split("/")[-1]
                install = {"skill": ".agents/skills", "agent": ".agents/agents", "flow": ".agents/flows",
                           **{k[:-1]: v for k, v in app.get("install", {}).items()}}[kind]
                n = sum(1 for f in files if f.startswith(f"{install}/{name}/")
                        or f.startswith(f"{install}/{name}.") or f.startswith(f"{install}/{name.replace('-', '_')}_"))
                models = ", ".join(f"{r} = {app.get('models', {}).get(r, {}).get('type', 'unbound')}"
                                   for r in p["roles"].get((kind, path), []))
                items.append(
                    f'<li><span class="kind">{kind}</span> <b>{e(path)}</b> '
                    f'<span class="pill">{e(meta.get("version", "?"))}</span> '
                    f'<span class="pill">{e(meta.get("status", "not in catalog"))}</span> '
                    f'<span class="pill">{e(meta.get("tier", ""))}</span> '
                    f'<span class="pill">{n} locked file{"" if n == 1 else "s"}</span>'
                    + (f' <span class="pill ok">{e(models)}</span>' if models else "") + "</li>")
        errs = "".join(f"<li class='bad-t'>{e(x)}</li>" for x in p["errors"])
        commit = (lock.get("commit") or "none")[:12]
        trees.append(
            f'<section class="box" id="p-{e(p["name"])}"><h3>{e(p["name"])}</h3>'
            f'<p class="q">revision {e(app["revision"])} · lock commit {e(commit)} · {e(p["sync"])}</p>'
            f'<ul class="tree">{"".join(items)}</ul>'
            + (f"<p>Policy</p><ul>{errs}</ul>" if errs else "") + "</section>")
    projects = data["projects"]
    head = "".join(f"<th>{e(p['name'])}</th>" for p in projects)
    usage = []
    for (kind, path), meta in sorted(data["catalog"].items()):
        key = kind + "s"
        cells = []
        for p in projects:
            if path in p["app"].get(key, []):
                cls = ' class="old"' if p["behind"] else ""
                cells.append(f'<td class="c"><span{cls}>{e(p["app"]["revision"])}</span></td>')
            else:
                cells.append('<td class="c"></td>')
        usage.append(f"<tr><td>{kind}</td><td>{e(path)}</td><td>{e(meta.get('status', ''))}</td>{''.join(cells)}</tr>")
    built = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>skillsync dashboard</title>
<style>
:root {{ --bg:#f6f7f8; --panel:#fff; --ink:#1f2933; --muted:#6b7785; --line:#d9dee3; --teal:#4CBB9D;
  --blue:#b3cde0; --warn:#b26b00; --bad:#c9302c; --ok:#2e7d55; --chip:#eef1f4; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--bg); color:var(--ink); font:14px/1.5 ui-monospace,SFMono-Regular,Menlo,monospace; }}
header {{ display:flex; gap:24px; align-items:baseline; padding:12px 20px; background:var(--ink); color:#fff; }}
header h1 {{ font-size:16px; margin:0; }} header span {{ color:#b8c4cf; }}
nav {{ display:flex; gap:16px; padding:10px 20px; background:var(--panel); border-bottom:1px solid var(--line); }}
nav a {{ color:var(--ink); }}
main {{ padding:20px; max-width:1400px; }}
h2 {{ font-size:15px; margin:28px 0 4px; }} .q {{ color:var(--muted); margin:0 0 12px; }}
.wrap {{ overflow-x:auto; }}
table {{ width:100%; border-collapse:collapse; background:var(--panel); border:1px solid var(--line); }}
th,td {{ text-align:left; padding:7px 10px; border-bottom:1px solid var(--line); white-space:nowrap; }}
th {{ background:var(--chip); }} td.c {{ text-align:center; }}
.st {{ display:inline-flex; align-items:center; gap:6px; }}
.dot {{ width:9px; height:9px; border-radius:50%; display:inline-block; }}
.st.ok .dot {{ background:var(--ok); }} .st.warn .dot {{ background:var(--warn); }} .st.bad .dot {{ background:var(--bad); }}
.tag {{ background:var(--chip); padding:1px 7px; border-radius:4px; }} .tag.mcp {{ background:var(--blue); }}
.btn {{ border:1px solid var(--ink); padding:2px 8px; color:var(--ink); text-decoration:none; }}
.box {{ background:var(--panel); border:1px solid var(--line); padding:4px 16px 12px; margin-bottom:14px; }}
.tree {{ list-style:none; padding-left:0; }} .tree li {{ padding:3px 0; }}
.kind {{ display:inline-block; width:4.5em; color:var(--muted); font-size:12px; text-transform:uppercase; }}
.pill {{ font-size:11px; border:1px solid var(--line); border-radius:9px; padding:0 7px; color:var(--muted); }}
.pill.ok {{ border-color:var(--ok); color:var(--ok); }}
.old {{ color:var(--warn); font-weight:600; }} .bad-t {{ color:var(--bad); }}
footer {{ color:var(--muted); padding:0 20px 20px; font-size:12px; }}
</style></head>
<body>
<header><h1>skillsync dashboard</h1><span>hub {e(hub["source"])} at {e(hub.get("revision", "main"))} ({e(data["head"][:12])})</span></header>
<nav><a href="#projects">Projects</a><a href="#trees">Project tree</a><a href="#usage">Usage</a></nav>
<main>
<h2 id="projects">Projects</h2><p class="q">Which projects are behind or out of policy?</p>
<div class="wrap"><table><tr><th>Project</th><th>Revision</th><th>Delivery</th><th>Sync</th><th>Policy</th>
<th>Flows</th><th>Agents</th><th>Skills</th><th>Hub</th><th></th></tr>{"".join(rows)}</table></div>
<h2 id="trees">Project tree</h2><p class="q">What runs in each project, and on which model?</p>
{"".join(trees)}
<h2 id="usage">Usage</h2><p class="q">Who is affected if a hub item changes? Orange marks a project behind the hub.</p>
<div class="wrap"><table><tr><th>Kind</th><th>Item</th><th>Status</th>{head}</tr>{"".join(usage)}</table></div>
</main>
<footer>Built {built}. Read only: the page reads manifests and lockfiles and never writes to a repository.
Sync status compares each lockfile with the hub; installed files are not committed, so drift shows only in <code>skillsync status</code>.</footer>
</body></html>
"""


def main(config_path: Path, out: Path) -> int:
    config = load_yaml(config_path)
    data = collect(config, config_path.parent)
    out.write_text(render_html(data))
    summary = {p["name"]: {"sync": p["sync"], "policy_errors": len(p["errors"])} for p in data["projects"]}
    print(json.dumps(summary, indent=2))
    print(f"wrote {out}")
    return 0
