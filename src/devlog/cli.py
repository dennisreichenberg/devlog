"""CLI entry point for devlog."""

import sys
from datetime import date, timedelta

import click
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table

from .llm import OLLAMA_DEFAULT_URL, DEFAULT_MODEL
from .store import (
    add_entry,
    current_week_start,
    get_all_entries,
    get_entries_for_date,
    get_entries_for_week,
    get_recent_entries,
)

console = Console()
err = Console(stderr=True)


@click.group()
def main() -> None:
    """devlog — AI-powered developer diary.

    \b
    Log your daily work, then generate summaries with local LLMs.

    \b
    Quick start:
      devlog add "Implemented JWT refresh token rotation"
      devlog add "Fixed the login redirect bug" --tag bugfix
      devlog summary week
      devlog pr
    """


@main.command("add")
@click.argument("text")
@click.option("--tag", "-t", "tags", multiple=True, help="Tag(s) for this entry. Can be repeated.")
def add_cmd(text: str, tags: tuple[str, ...]) -> None:
    """Log a work entry for today.

    \b
    Examples:
      devlog add "Refactored auth middleware"
      devlog add "Fixed login bug #123" -t bugfix -t auth
    """
    entry = add_entry(text, list(tags))
    tag_str = f" [{', '.join(tags)}]" if tags else ""
    console.print(f"[green]Logged[/green]{tag_str}: {text}")
    console.print(f"[dim]{entry['ts'][:10]}[/dim]")


@main.command("today")
def today_cmd() -> None:
    """Show today's log entries."""
    entries = get_entries_for_date(date.today())
    if not entries:
        console.print("[yellow]No entries today.[/yellow] Add one with: devlog add \"...\"")
        return

    console.print(f"[bold]Today ({date.today()})[/bold] — {len(entries)} entries\n")
    for e in entries:
        tags = f" [dim][{', '.join(e['tags'])}][/dim]" if e.get("tags") else ""
        console.print(f"  [dim]{e['ts'][11:16]}[/dim]{tags}  {e['text']}")


@main.command("log")
@click.option("--days", "-d", default=7, show_default=True, help="Number of past days to show.")
@click.option("--tag", "-t", default=None, help="Filter by tag.")
def log_cmd(days: int, tag: str | None) -> None:
    """Show recent log entries."""
    entries = get_recent_entries(days)
    if tag:
        entries = [e for e in entries if tag in e.get("tags", [])]

    if not entries:
        console.print(f"[yellow]No entries in the last {days} days.[/yellow]")
        return

    by_date: dict[str, list[dict]] = {}
    for e in entries:
        by_date.setdefault(e["date"], []).append(e)

    for d in sorted(by_date, reverse=True):
        console.print(f"\n[bold]{d}[/bold]")
        for e in by_date[d]:
            tags = f" [dim][{', '.join(e['tags'])}][/dim]" if e.get("tags") else ""
            console.print(f"  {e['text']}{tags}")


@main.command("summary")
@click.argument("period", type=click.Choice(["week", "today"]), default="week")
@click.option("--model", "-m", default=DEFAULT_MODEL, show_default=True)
@click.option("--host", default=OLLAMA_DEFAULT_URL, show_default=True)
@click.option("--copy", is_flag=True, help="Copy output to clipboard.")
def summary_cmd(period: str, model: str, host: str, copy: bool) -> None:
    """Generate an AI summary of your work.

    PERIOD: 'week' (default) or 'today'
    """
    from .llm import generate_standup, generate_weekly_summary

    if period == "today":
        entries = get_entries_for_date(date.today())
        label = f"today ({date.today()})"
        generator = lambda e: generate_standup(e, model=model, base_url=host)  # noqa: E731
        title = "Standup Update"
    else:
        week_start = current_week_start()
        entries = get_entries_for_week(week_start)
        label = f"week of {week_start}"
        generator = lambda e: generate_weekly_summary(e, model=model, base_url=host)  # noqa: E731
        title = "Weekly Summary"

    if not entries:
        err.print(f"[yellow]No entries for {label}.[/yellow]")
        sys.exit(1)

    console.print(f"[dim]Summarizing {len(entries)} entries from {label} with {model}…[/dim]\n")
    try:
        with console.status("[bold green]Generating summary…"):
            result = generator(entries)
    except (ConnectionError, RuntimeError) as e:
        err.print(f"[red]LLM error:[/red] {e}")
        sys.exit(1)

    console.print(Panel(Markdown(result), title=title, border_style="green"))

    if copy:
        try:
            import subprocess
            subprocess.run(["pbcopy"], input=result.encode(), check=True)
            console.print("[dim]Copied to clipboard.[/dim]")
        except Exception:
            console.print("[dim]--copy: clipboard not available on this system.[/dim]")


@main.command("pr")
@click.option("--days", "-d", default=7, show_default=True, help="Days of entries to include.")
@click.option("--model", "-m", default=DEFAULT_MODEL, show_default=True)
@click.option("--host", default=OLLAMA_DEFAULT_URL, show_default=True)
@click.option("--copy", is_flag=True, help="Copy output to clipboard.")
def pr_cmd(days: int, model: str, host: str, copy: bool) -> None:
    """Generate a PR description from recent log entries."""
    from .llm import generate_pr_description

    entries = get_recent_entries(days)
    if not entries:
        err.print(f"[yellow]No entries in the last {days} days.[/yellow]")
        sys.exit(1)

    console.print(f"[dim]Generating PR description from {len(entries)} entries ({days}d) using {model}…[/dim]\n")
    try:
        with console.status("[bold green]Generating PR description…"):
            result = generate_pr_description(entries, model=model, base_url=host)
    except (ConnectionError, RuntimeError) as e:
        err.print(f"[red]LLM error:[/red] {e}")
        sys.exit(1)

    console.print(Panel(Markdown(result), title="PR Description", border_style="cyan"))

    if copy:
        try:
            import subprocess
            subprocess.run(["pbcopy"], input=result.encode(), check=True)
            console.print("[dim]Copied to clipboard.[/dim]")
        except Exception:
            console.print("[dim]--copy: clipboard not available on this system.[/dim]")


@main.command("stats")
def stats_cmd() -> None:
    """Show entry statistics."""
    entries = get_all_entries()
    if not entries:
        console.print("[yellow]No entries yet.[/yellow]")
        return

    all_tags: dict[str, int] = {}
    by_date: dict[str, int] = {}
    for e in entries:
        by_date[e["date"]] = by_date.get(e["date"], 0) + 1
        for t in e.get("tags", []):
            all_tags[t] = all_tags.get(t, 0) + 1

    active_days = len(by_date)
    total = len(entries)
    streak = _compute_streak(list(by_date.keys()))

    console.print(f"[bold]devlog stats[/bold]\n")
    console.print(f"  Total entries:  [cyan]{total}[/cyan]")
    console.print(f"  Active days:    [cyan]{active_days}[/cyan]")
    console.print(f"  Current streak: [cyan]{streak} days[/cyan]")

    if all_tags:
        console.print()
        table = Table(title="Tags", show_header=True)
        table.add_column("Tag")
        table.add_column("Count", justify="right")
        for tag, count in sorted(all_tags.items(), key=lambda x: -x[1]):
            table.add_row(tag, str(count))
        console.print(table)


def _compute_streak(dates: list[str]) -> int:
    if not dates:
        return 0
    sorted_dates = sorted(set(dates), reverse=True)
    today = date.today().isoformat()
    if sorted_dates[0] not in (today, (date.today() - timedelta(days=1)).isoformat()):
        return 0
    streak = 1
    for i in range(1, len(sorted_dates)):
        prev = date.fromisoformat(sorted_dates[i - 1])
        curr = date.fromisoformat(sorted_dates[i])
        if (prev - curr).days == 1:
            streak += 1
        else:
            break
    return streak
