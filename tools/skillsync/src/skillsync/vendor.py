"""Copy skills from upstream repositories at a pinned commit, and keep them identical to it.

Each vendored skill's catalog entry records where it came from (`upstream`). `validate`
fails when the folder no longer matches the recorded digest, so local edits cannot
drift from the source; project changes go in overlays instead.
"""

from __future__ import annotations

import hashlib
import io
import re
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path

import yaml

from .hub import PolicyError, _git, _mirror, load_yaml, skill_frontmatter

LICENSE_COPY = "LICENSE.upstream"  # the repository's license, added when the skill folder has none
URL = re.compile(r"^(https://github\.com/[^/]+/[^/]+?)(?:\.git)?/tree/([^/]+)/(.+?)/?$")


class VendorError(Exception):
    """An upstream skill cannot be vendored."""


def parse_url(url: str) -> tuple[str, str, str]:
    """Split https://github.com/OWNER/REPO/tree/REF/PATH into repo, ref and path."""
    m = URL.match(url)
    if not m:
        raise VendorError(f"expected https://github.com/OWNER/REPO/tree/REF/PATH, got {url}")
    return m.group(1), m.group(2), m.group(3)


def tree_digest(folder: Path) -> str:
    """One SHA-256 over every file's relative path and digest, leaving out the license copy."""
    h = hashlib.sha256()
    for f in sorted(p for p in folder.rglob("*") if p.is_file() and p.name != LICENSE_COPY):
        h.update(f"{f.relative_to(folder).as_posix()}\0{hashlib.sha256(f.read_bytes()).hexdigest()}\n".encode())
    return h.hexdigest()


def _spdx(text: str) -> str:
    head = text.lstrip()[:200]
    for key, spdx in (("MIT License", "MIT"), ("Apache License", "Apache-2.0")):
        if head.startswith(key):
            return spdx
    return "see LICENSE"


def _owner(repo: str, group: str) -> str:
    m = re.match(r"^https://github\.com/([^/]+)/", repo)
    return m.group(1) if m else group


def vendor(hub_root: Path, repo: str, ref: str, path: str, group: str) -> dict:
    """Copy REPO's skill folder PATH at REF into skills/GROUP/ and record it in the catalog."""
    mirror = _mirror(repo)
    commit = _git("rev-parse", f"{ref}^{{commit}}", cwd=mirror)
    path = path.strip("/")
    name = path.split("/")[-1]
    try:
        tar = subprocess.run(["git", "archive", commit, path], cwd=mirror, check=True, capture_output=True).stdout
    except subprocess.CalledProcessError as e:
        raise VendorError(f"{repo}: no {path} at {commit[:12]}") from e
    with tempfile.TemporaryDirectory() as tmp:
        with tarfile.open(fileobj=io.BytesIO(tar)) as t:
            t.extractall(tmp, filter="data")
        src = Path(tmp) / path
        try:
            fm = skill_frontmatter(src)
        except (FileNotFoundError, PolicyError) as e:
            raise VendorError(f"{path}: no SKILL.md with frontmatter") from e
        if fm.get("name") != name:
            raise VendorError(f"{path}: frontmatter name {fm.get('name')!r} != folder {name!r}")
        if "allowed-tools" in fm:
            raise VendorError(f"{path}: sets allowed-tools, which the default policy refuses (permissionGrants: none)")
        own = [f for f in src.iterdir() if f.is_file() and f.name.upper().startswith("LICENSE")]
        if own:
            license_text = own[0].read_text()
        else:
            root = [n for n in _git("ls-tree", "--name-only", commit, cwd=mirror).splitlines()
                    if n.upper().startswith("LICENSE")]
            if not root:
                raise VendorError(f"{repo}: no license at {commit[:12]}, so it is not vendored")
            license_text = _git("show", f"{commit}:{root[0]}", cwd=mirror) + "\n"
            (src / LICENSE_COPY).write_text(license_text)
        dest = hub_root / "skills" / group / name
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(src, dest)
    upstream = {"repo": repo, "ref": ref, "path": path, "commit": commit,
                "license": fm.get("license") or _spdx(license_text), "digest": tree_digest(dest)}
    item = {"kind": "skill", "path": f"{group}/{name}", "version": "0.1.0", "owner": _owner(repo, group),
            "status": "draft", "tier": "standard", "upstream": upstream}
    _upsert(hub_root / "catalog.yaml", item)
    return item


def _upsert(catalog: Path, item: dict) -> None:
    """Add or replace ITEM; a new upstream commit bumps the minor version and resets status to draft."""
    text = catalog.read_text()
    header = "".join(line for line in text.splitlines(True)[:5] if line.startswith("#"))
    doc = yaml.safe_load(text)
    items = doc["spec"]["items"]
    for i, old in enumerate(items):
        if (old["kind"], old["path"]) == (item["kind"], item["path"]):
            if old.get("upstream", {}).get("commit") == item["upstream"]["commit"]:
                item = {**old, "upstream": item["upstream"]}
            else:
                major, minor, _ = (int(x) for x in old["version"].split("."))
                item = {**old, "version": f"{major}.{minor + 1}.0", "status": "draft", "upstream": item["upstream"]}
            items[i] = item
            break
    else:
        items.append(item)
    catalog.write_text(header + yaml.safe_dump(doc, sort_keys=False, width=1000))


def vendored(hub_root: Path) -> list[dict]:
    return [i for i in load_yaml(hub_root / "catalog.yaml")["spec"]["items"] if i.get("upstream")]


def drift_errors(hub_root: Path) -> list[str]:
    """Vendored skills whose files no longer match their upstream digest."""
    errors = []
    for item in vendored(hub_root):
        folder = hub_root / "skills" / item["path"]
        if folder.is_dir() and tree_digest(folder) != item["upstream"]["digest"]:
            errors.append(f"skill {item['path']}: differs from upstream {item['upstream']['commit'][:12]}; "
                          "change it upstream and run skillsync vendor --update, or add an overlay")
    return errors


def check(hub_root: Path, update: bool = False) -> list[str]:
    """Report upstream commits that changed each vendored skill; with UPDATE, vendor the new commit."""
    lines = []
    for item in vendored(hub_root):
        up = item["upstream"]
        mirror = _mirror(up["repo"])
        new = _git("rev-parse", f"{up['ref']}^{{commit}}", cwd=mirror)
        log = _git("log", "--format=%h %s", f"{up['commit']}..{new}", "--", up["path"], cwd=mirror)
        if not log:
            continue
        lines.append(f"* `{item['path']}`: {up['repo']} {up['commit'][:12]} to {new[:12]}")
        lines += [f"    * {c}" for c in log.splitlines()]
        if update:
            try:
                vendor(hub_root, up["repo"], up["ref"], up["path"], item["path"].split("/")[0])
            except VendorError as e:
                lines.append(f"    * not updated: {e}")
    return lines
