"""Put installed skills in front of a flow's agents.

Agent Spec and WayFlow do not read SKILL.md, so sync adds one of three
blocks to each Agent's system prompt (manifest `skillPrompt`):

  catalog  name and description of each skill, plus load_skill and
           read_skill_resource server tools (the default)
  preload  the full SKILL.md body of each skill (required for regulated flows)
  names    skill names only (a baseline for gold set comparisons)

The tools read only the installed copies under the skills folder, which
`skillsync run` checks against the lockfile first.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Callable

MODES = ("catalog", "preload", "names")
TOOL_NAMES = ("load_skill", "read_skill_resource")
_TEMPLATE = re.compile(r"{{|{%|{#")  # Agent Spec reads {{name}} in a prompt as an input


class SkillError(Exception):
    """A skill cannot be put in a prompt or read."""


def _split(text: str) -> tuple[str, str]:
    """Frontmatter text and body of a SKILL.md."""
    m = re.match(r"^---\n(.*?\n)---\n", text, re.S)
    return (m.group(1), text[m.end():]) if m else ("", text)


def _description(text: str) -> str:
    import yaml
    return " ".join(str((yaml.safe_load(_split(text)[0]) or {}).get("description", "")).split())


def _str(title: str, description: str) -> dict:
    return {"title": title, "description": description, "type": "string"}


def _tool(name: str, description: str, inputs: list[dict]) -> dict:
    return {"component_type": "ServerTool", "id": name, "name": name, "description": description,
            "metadata": {}, "inputs": inputs, "outputs": [_str("content", "File text")],
            "requires_confirmation": False}


TOOLS_SPEC = [
    _tool("load_skill", "Return the full SKILL.md of an installed skill.",
          [_str("name", "Skill name from the catalog")]),
    _tool("read_skill_resource", "Return a file inside an installed skill, such as references/x.md.",
          [_str("name", "Skill name from the catalog"), _str("path", "Path relative to the skill folder")]),
]


def prompt_block(paths: list[str], skill_dir: Callable[[str], Path], mode: str) -> str:
    """The text sync appends to an agent's system prompt. SKILL_DIR maps r/r-program to its folder."""
    names = [p.split("/")[-1] for p in paths]
    if mode == "names":
        return "Skills: " + ", ".join(names) + "."
    texts = {p.split("/")[-1]: (skill_dir(p) / "SKILL.md").read_text() for p in paths}
    if mode == "preload":
        parts = [f'<skill name="{n}">\n{_split(t)[1].strip()}\n</skill>' for n, t in texts.items()]
        block = "Follow these skills.\n\n" + "\n\n".join(parts)
    else:
        rows = [f"<skill><name>{n}</name><description>{_description(t)}</description></skill>"
                for n, t in texts.items()]
        block = ("<available_skills>\n" + "\n".join(rows) + "\n</available_skills>\n"
                 "When a task matches a skill's description, call load_skill with its name before you "
                 "start. Call read_skill_resource for a file the skill points to.")
    if _TEMPLATE.search(block):
        raise SkillError(f"skill text for {', '.join(names)} has template markers " + "({{, {% or {#)")
    return block


def add_to_flow(spec, skill_dir: Callable[[str], Path], mode: str) -> None:
    """Edit every Agent in a flow document in place."""
    if isinstance(spec, dict):
        if spec.get("component_type") == "Agent" and spec.get("metadata", {}).get("skills"):
            block = prompt_block(spec["metadata"]["skills"], skill_dir, mode)
            spec["system_prompt"] = spec.get("system_prompt", "").rstrip() + "\n\n" + block
            if mode == "catalog":
                spec["tools"] = [t for t in spec.get("tools", []) if t.get("name") not in TOOL_NAMES] + TOOLS_SPEC
        for v in spec.values():
            add_to_flow(v, skill_dir, mode)
    elif isinstance(spec, list):
        for v in spec:
            add_to_flow(v, skill_dir, mode)


def tools(skills_root: Path, names: list[str]) -> dict:
    """load_skill and read_skill_resource, limited to NAMES under SKILLS_ROOT.

    A refusal comes back as text, so the model sees it and the run goes on.
    """
    root = skills_root.resolve()

    def load_skill(name: str) -> str:
        if name not in names:
            return f"error: no skill {name!r}; choose one of {', '.join(names)}"
        return (root / name / "SKILL.md").read_text()

    def read_skill_resource(name: str, path: str) -> str:
        if name not in names:
            return f"error: no skill {name!r}; choose one of {', '.join(names)}"
        base = (root / name).resolve()
        target = (base / path).resolve()
        if not target.is_relative_to(base) or not target.is_file():
            return f"error: {path!r} is not a file in skill {name}"
        return target.read_text()

    return {"load_skill": load_skill, "read_skill_resource": read_skill_resource}


def flow_skills(spec) -> set[str]:
    """Skill paths named by the flow and its agents."""
    found: set[str] = set()
    if isinstance(spec, dict):
        found |= set(spec.get("metadata", {}).get("skills", []) if isinstance(spec.get("metadata"), dict) else [])
        for v in spec.values():
            found |= flow_skills(v)
    elif isinstance(spec, list):
        for v in spec:
            found |= flow_skills(v)
    return found
