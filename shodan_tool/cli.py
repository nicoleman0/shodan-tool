import json
import os
from datetime import datetime
from pathlib import Path
from typing import Optional, List

import click
from rich.console import Console
from rich.table import Table
import yaml

from .api import ShodanClient

console = Console()

ROOT = Path(os.getcwd())
PRESETS_PATH = Path(__file__).with_name("presets.yaml")
ENV_PATH = ROOT / ".env"
RESULTS_DIR = ROOT / "results"


def _select_fields(data: List[dict], fields: Optional[List[str]]):
    if not fields:
        return data
    selected = []
    for item in data:
        selected.append({k: item.get(k) for k in fields})
    return selected


@click.group()
def cli():
    """Shodan Tool CLI"""
    pass


@cli.command()
@click.option("api_key", "--key", prompt=True, hide_input=True, help="Your Shodan API key")
def init(api_key: str):
    """Save SHODAN_API_KEY to .env in the project root."""
    ENV_PATH.write_text(f"SHODAN_API_KEY={api_key}\n")
    console.print(f"Saved API key to [bold]{ENV_PATH}[/bold]")


@cli.command()
@click.argument("query")
@click.option("--limit", default=50, help="Max results to fetch")
@click.option("--fields", default="", help="Comma-separated keys to output (client-side filter)")
@click.option("--output", default="", help="Optional JSON file path to save results")
def search(query: str, limit: int, fields: str, output: str):
    """Run a Shodan search."""
    client = ShodanClient()
    if not client.validate_key():
        console.print("[red]Invalid API key. Run init first or check .env[/red]")
        raise SystemExit(1)
    try:
        matches = client.search(query, limit=limit)
    except RuntimeError as e:
        msg = str(e)
        if "403" in msg or "Access denied" in msg:
            console.print("[red]Access denied[/red]: Your plan may not permit host search.\n"
                          "- Ensure your Shodan account has API access for searches.\n"
                          "- Try a smaller query or check remaining query credits with 'status'.")
        else:
            console.print(f"[red]Search failed:[/red] {msg}")
        raise SystemExit(1)
    field_list = [f.strip() for f in fields.split(",") if f.strip()] or None
    selected = _select_fields(matches, field_list)

    if output:
        path = Path(output)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(selected, indent=2))
        console.print(f"Saved {len(selected)} results to [bold]{path}[/bold]")
    else:
        # Pretty print table if fields provided, else JSON
        if field_list:
            table = Table(title=f"Shodan results: {query}")
            for f in field_list:
                table.add_column(f)
            for item in selected:
                row = [str(item.get(f, "")) for f in field_list]
                table.add_row(*row)
            console.print(table)
        else:
            console.print_json(data=selected)


@cli.command()
def status():
    """Show Shodan API info: plan limits and credits."""
    try:
        client = ShodanClient()
    except ValueError as e:
        console.print(f"[red]{e}[/red]")
        raise SystemExit(1)

    try:
        info = client.info()
    except RuntimeError as e:
        console.print(f"[red]Failed to retrieve API info:[/red] {e}")
        raise SystemExit(1)

    console.print_json(data=info)


@cli.group()
def presets():
    """Preset queries commands."""
    pass


@presets.command("list")
def presets_list():
    """List available presets."""
    with PRESETS_PATH.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    items = data.get("presets", [])
    table = Table(title="Available Presets")
    table.add_column("name")
    table.add_column("description")
    table.add_column("query")
    for p in items:
        table.add_row(p.get("name", ""), p.get("description", ""), p.get("query", ""))
    console.print(table)


@presets.command("run")
@click.argument("name")
@click.option("--limit", default=50, help="Max results to fetch")
@click.option("--fields", default="ip_str,port,org", help="Comma-separated keys to output")
@click.option("--output", default="", help="Optional JSON file path to save results")
def presets_run(name: str, limit: int, fields: str, output: str):
    """Run a named preset query."""
    with PRESETS_PATH.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    items = data.get("presets", [])
    preset = next((p for p in items if p.get("name") == name), None)
    if not preset:
        console.print(f"[red]Preset not found:[/red] {name}")
        raise SystemExit(1)

    query = preset.get("query")
    client = ShodanClient()
    if not client.validate_key():
        console.print("[red]Invalid API key. Run init first or check .env[/red]")
        raise SystemExit(1)

    try:
        matches = client.search(query, limit=limit)
    except RuntimeError as e:
        msg = str(e)
        if "403" in msg or "Access denied" in msg:
            console.print("[red]Access denied[/red]: Your plan may not permit host search.\n"
                          "- Ensure your Shodan account has API access for searches.\n"
                          "- Try a smaller query or check remaining query credits with 'status'.")
        else:
            console.print(f"[red]Search failed:[/red] {msg}")
        raise SystemExit(1)
    field_list = [f.strip() for f in fields.split(",") if f.strip()] or None
    selected = _select_fields(matches, field_list)

    if not output:
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
        output = str(RESULTS_DIR / f"{name}-{timestamp}.json")

    Path(output).write_text(json.dumps(selected, indent=2))
    console.print(f"Saved {len(selected)} results to [bold]{output}[/bold]")


if __name__ == "__main__":
    cli()
