"""Read a hub at a pinned revision and check it against policy."""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import subprocess
import tarfile
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import jsonschema
import yaml

STATUS_ORDER = {"draft": 0, "stable": 1, "validated": 2}
CACHE = Path(os.environ.get("SKILLSYNC_CACHE", Path.home() / ".cache" / "skillsync"))


class PolicyError(Exception):
    """A manifest or hub item breaks a policy rule."""


class HubError(Exception):
    """The hub source cannot be read."""


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_yaml(path: Path) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def check_schema(doc: dict, schemas: Path) -> None:
    """Validate a manifest against the JSON Schema for its kind."""
    name = {"Application": "application", "Catalog": "catalog", "Policy": "policy"}[doc["kind"]]
    schema = json.loads((schemas / f"{name}.schema.json").read_text())
    jsonschema.validate(doc, schema)


def _git(*args: str, cwd: Path | None = None) -> str:
    out = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return out.stdout.strip()


@dataclass
class Hub:
    """A hub checked out at one commit in a temporary folder."""

    root: Path
    commit: str
    _tmp: tempfile.TemporaryDirectory | None = field(default=None, repr=False)

    @classmethod
    def fetch(cls, source: str, revision: str) -> "Hub":
        """Mirror the hub into the cache and extract REVISION."""
        mirror = _mirror(source)
        commit = _git("rev-parse", f"{revision}^{{commit}}", cwd=mirror)
        tar = subprocess.run(["git", "archive", commit], cwd=mirror, check=True, capture_output=True).stdout
        tmp = tempfile.TemporaryDirectory(prefix="skillsync-")
        with tarfile.open(fileobj=io.BytesIO(tar)) as t:
            t.extractall(tmp.name, filter="data")
        return cls(Path(tmp.name), commit, tmp)

    def catalog(self) -> dict[tuple[str, str], dict]:
        doc = load_yaml(self.root / "catalog.yaml")
        check_schema(doc, self.root / "schemas")
        return {(i["kind"], i["path"]): i for i in doc["spec"]["items"]}

    def policy(self, name: str) -> dict:
        doc = load_yaml(self.root / "policies" / f"{name}.policy.yaml")
        check_schema(doc, self.root / "schemas")
        return doc["spec"]

    def skill_dir(self, path: str) -> Path:
        return self.root / "skills" / path

    def agent_file(self, path: str) -> Path:
        return self.root / "agents" / f"{path}.agentspec.yaml"

    def flow_file(self, path: str) -> Path:
        return self.root / "flows" / f"{path}.agentspec.yaml"

    def flow_gold(self, path: str) -> Path:
        """Gold set for a flow: cases with approved checks (optional)."""
        return self.flow_file(path).with_name(self.flow_file(path).name.replace(".agentspec.yaml", ".gold.yaml"))

    def flow_scores(self, path: str) -> Path:
        """Reviewed eval scores for a flow, one entry per model (optional)."""
        return self.flow_file(path).with_name(self.flow_file(path).name.replace(".agentspec.yaml", ".scores.yaml"))

    def flow_tools(self, path: str) -> Path:
        """Python module of server tools that ships beside a flow (optional)."""
        f = self.flow_file(path)
        return f.with_name(f.name.removesuffix(".agentspec.yaml").replace("-", "_") + "_tools.py")


def llm_roles(spec) -> set[str]:
    """Every role an Agent Spec document leaves to the project (llm_config refs)."""
    roles: set[str] = set()
    if isinstance(spec, dict):
        ref = spec.get("llm_config")
        if isinstance(ref, dict) and "$component_ref" in ref:
            roles.add(ref["$component_ref"])
        for v in spec.values():
            roles |= llm_roles(v)
    elif isinstance(spec, list):
        for v in spec:
            roles |= llm_roles(v)
    return roles


def _mirror(source: str) -> Path:
    """Clone or refresh a bare mirror of the hub in the cache."""
    src = source if "://" in source or source.startswith("git@") else str(Path(source).expanduser().resolve())
    mirror = CACHE / hashlib.sha256(src.encode()).hexdigest()[:16]
    try:
        if mirror.exists():
            _git("fetch", "-q", "--tags", "--prune", "origin", "+refs/*:refs/*", cwd=mirror)
        else:
            mirror.parent.mkdir(parents=True, exist_ok=True)
            _git("clone", "-q", "--mirror", src, str(mirror))
    except subprocess.CalledProcessError as e:
        raise HubError(f"cannot read hub {src}: {e.stderr.strip()}") from e
    return mirror


RELEASE = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")


def releases(source: str) -> list[str]:
    """Release tags (vX.Y.Z) on the hub, oldest first."""
    tags = [t for t in _git("tag", "-l", cwd=_mirror(source)).split() if RELEASE.match(t)]
    return sorted(tags, key=lambda t: tuple(int(x) for x in RELEASE.match(t).groups()))


def newest_release(source: str, current: str, rng: str | None) -> str | None:
    """The newest release after CURRENT that RNG allows, or None."""
    if not RELEASE.match(current):
        return None
    now = tuple(int(x) for x in RELEASE.match(current).groups())
    ok = [t for t in releases(source)
          if tuple(int(x) for x in RELEASE.match(t).groups()) > now
          and (not rng or _version_ok(t[1:], rng))]
    return ok[-1] if ok else None


def skill_frontmatter(skill: Path) -> dict:
    text = (skill / "SKILL.md").read_text()
    m = re.match(r"^---\n(.*?\n)---\n", text, re.S)
    if not m:
        raise PolicyError(f"{skill.name}: SKILL.md has no frontmatter")
    return yaml.safe_load(m.group(1))


def _version_ok(version: str, spec: str) -> bool:
    """Check a dotted version against '>=a.b,<c' style bounds."""
    v = tuple(int(x) for x in version.split("."))
    for part in spec.split(","):
        op, bound = re.match(r"\s*(>=|<=|<|>|==)\s*([\d.]+)", part).groups()
        b = tuple(int(x) for x in bound.split("."))
        n = max(len(v), len(b))
        a, c = v + (0,) * (n - len(v)), b + (0,) * (n - len(b))
        if not {">=": a >= c, "<=": a <= c, "<": a < c, ">": a > c, "==": a == c}[op]:
            return False
    return True


def enforce(hub: Hub, app: dict) -> list[str]:
    """Return every policy violation for this application at this hub commit."""
    errors: list[str] = []
    catalog = hub.catalog()
    for name in app.get("policies", ["default"]):
        pol = hub.policy(name)
        allowed = pol.get("providers", {}).get("allowed")
        for role, binding in app.get("models", {}).items():
            if allowed is not None and binding["type"] not in allowed:
                errors.append(f"policy {name}: model {role} uses {binding['type']}, not in {allowed}")
        floor = STATUS_ORDER[pol.get("catalog", {}).get("minStatus", "draft")]
        for kind, key in (("skill", "skills"), ("agent", "agents"), ("flow", "flows")):
            for path in app.get(key, []):
                item = catalog.get((kind, path))
                if item is None:
                    errors.append(f"{kind} {path}: not in catalog")
                elif STATUS_ORDER[item["status"]] < floor:
                    errors.append(f"policy {name}: {kind} {path} is {item['status']}, below {pol['catalog']['minStatus']}")
        if pol.get("skills", {}).get("permissionGrants") == "none":
            for path in app.get("skills", []):
                if hub.skill_dir(path).is_dir() and "allowed-tools" in skill_frontmatter(hub.skill_dir(path)):
                    errors.append(f"policy {name}: skill {path} sets allowed-tools")
        rng = pol.get("agentspecVersion")
        docs = [("agent", p, hub.agent_file(p)) for p in app.get("agents", [])]
        docs += [("flow", p, hub.flow_file(p)) for p in app.get("flows", [])]
        for kind, path, f in docs:
            if not f.exists():
                continue
            spec = load_yaml(f)
            if rng and not _version_ok(str(spec.get("agentspec_version", "0")), rng):
                errors.append(f"policy {name}: {kind} {path} agentspec_version {spec.get('agentspec_version')} not {rng}")
            for role in sorted(llm_roles(spec)):
                if role not in app.get("models", {}):
                    errors.append(f"{kind} {path}: role {role} has no model binding")
    return errors + flow_skill_errors(hub, app, catalog)


def flow_skill_errors(hub: Hub, app: dict, catalog: dict) -> list[str]:
    """A flow's skills must be installed as files, and fit in its agents' prompts."""
    from . import skills
    errors: list[str] = []
    mode = app.get("skillPrompt", "catalog")
    for path in app.get("flows", []):
        f = hub.flow_file(path)
        if not f.exists():
            continue
        spec = load_yaml(f)
        needed = skills.flow_skills(spec)
        if not needed:
            continue
        if app.get("delivery", "files") != "files":
            errors.append(f"flow {path}: its skills need delivery: files")
        missing = sorted(needed - set(app.get("skills", [])))
        errors += [f"flow {path}: skill {s} is not in skills:" for s in missing]
        if catalog.get(("flow", path), {}).get("tier") == "regulated" and mode != "preload":
            errors.append(f"flow {path}: regulated flows need skillPrompt: preload")
        if not missing:
            try:
                skills.add_to_flow(spec, hub.skill_dir, mode)
            except skills.SkillError as e:
                errors.append(f"flow {path}: {e}")
    return errors
