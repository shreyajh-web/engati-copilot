from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import importlib.resources as resources
from importlib.resources.abc import Traversable


@dataclass(frozen=True)
class ScaffoldError(Exception):
    message: str

    def __str__(self) -> str:
        return self.message


def _templates_root() -> Traversable:
    return resources.files("varb").joinpath("templates")


def list_templates() -> Iterable[str]:
    root = _templates_root()
    if not root.is_dir():
        return []
    return sorted([p.name for p in root.iterdir() if p.is_dir()])


def init_project(path: Path, template: str = "basic") -> None:
    root = _templates_root()
    src = root / template
    if not src.is_dir():
        available = ", ".join(list_templates())
        raise ScaffoldError(f"Unknown template '{template}'. Available: {available or '(none)'}")

    path.mkdir(parents=True, exist_ok=False)
    _copy_tree(src, path)
    _render_placeholders(path)


def _copy_tree(src: Traversable, dst: Path) -> None:
    def walk(node: Traversable, rel: Path) -> None:
        for child in node.iterdir():
            child_rel = rel / child.name
            out = dst / child_rel
            if child.is_dir():
                out.mkdir(parents=True, exist_ok=True)
                walk(child, child_rel)
            else:
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(child.read_bytes())

    walk(src, Path())


def _render_placeholders(root: Path) -> None:
    """
    Minimal placeholder rendering to keep templates dependency-free.
    Replaces {{PROJECT_NAME}} based on the root directory name.
    """
    project_name = root.name
    for file_path in root.rglob("*"):
        if not file_path.is_file():
            continue
        if file_path.suffix in {".png", ".jpg", ".jpeg", ".pdf"}:
            continue
        try:
            text = file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        text = text.replace("{{PROJECT_NAME}}", project_name)
        text = text.replace("{{PYTHON_PACKAGE}}", _to_py_pkg(project_name))
        file_path.write_text(text, encoding="utf-8")


def _to_py_pkg(name: str) -> str:
    cleaned = []
    for ch in name.lower():
        cleaned.append(ch if ch.isalnum() else "_")
    out = "".join(cleaned).strip("_")
    if not out:
        return "agent_app"
    if out[0].isdigit():
        out = f"app_{out}"
    return out
