from __future__ import annotations

import shutil
from pathlib import Path

import typer
from rich.console import Console

from varb.scaffold import init_project

app = typer.Typer(add_completion=False, help="Voice Agent Rapid Builder (VARB).")
console = Console()


@app.command("init")
def init_cmd(
    path: Path = typer.Argument(..., help="Target directory to create."),
    template: str = typer.Option("basic", help="Template name (e.g., basic)."),
    force: bool = typer.Option(False, help="Overwrite existing directory contents."),
) -> None:
    """Generate a new voice-agent project from a template."""
    if path.exists():
        if not force:
            raise typer.BadParameter(f"Target exists: {path}. Use --force to overwrite.")
        if path.is_file():
            raise typer.BadParameter(f"Target is a file: {path}.")
        shutil.rmtree(path)
    init_project(path=path, template=template)
    console.print(f"[green]Created[/green] {path} from template '{template}'.")
    console.print("Next:")
    console.print(f"  cd {path}")
    console.print('  pip install -e ".[dev]"')
    console.print("  python -m agent_app")


@app.command("templates")
def templates_cmd() -> None:
    """List installed templates."""
    from varb.scaffold import list_templates

    for t in list_templates():
        console.print(t)

if __name__ == "__main__":
    app()
