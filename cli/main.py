from __future__ import annotations

import asyncio
from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

app = typer.Typer(name="reviewbot", help="Autonomous AI code reviewer", add_completion=False)
console = Console()


def _require_path(path: str) -> Path:
    p = Path(path).resolve()
    if not p.exists():
        console.print(f"[red]Path does not exist: {p}[/red]")
        raise typer.Exit(1)
    return p


@app.command()
def index(
    path: str = typer.Argument(..., help="Path to the codebase to index"),
) -> None:
    """Index a codebase and display AST analysis results."""
    root = _require_path(path)

    from reviewbot.indexer.codebase_indexer import CodebaseIndexer

    console.print(f"[bold cyan]Indexing codebase:[/bold cyan] {root}")
    indexer = CodebaseIndexer()

    with console.status("[bold green]Analysing files...[/bold green]"):
        codebase_index = indexer.index(str(root))

    console.print(
        Panel(
            f"[green]Files:[/green] {len(codebase_index.files)}\n"
            f"[green]Total AST findings:[/green] {codebase_index.total_findings}\n"
            f"[green]Circular dependencies:[/green] {len(codebase_index.circular_dependencies)}\n"
            f"[green]Core modules:[/green] {', '.join(codebase_index.core_modules[:5]) or 'none'}",
            title="Codebase Index Summary",
        )
    )

    if codebase_index.circular_dependencies:
        console.print("\n[yellow]Circular Dependencies:[/yellow]")
        for cycle in codebase_index.circular_dependencies[:5]:
            console.print(f"  → {' → '.join(cycle)}")

    console.print(f"\n[bold green]Indexed at:[/bold green] {codebase_index.indexed_at}")


@app.command()
def review(
    path: str = typer.Argument(..., help="Path to the codebase to review"),
    diff: str | None = typer.Option(None, "--diff", "-d", help="PR diff content or file path"),
    output: str = typer.Option("report.md", "--output", "-o", help="Output file for report"),
    no_educator: bool = typer.Option(False, "--no-educator", help="Skip educator enrichment"),
) -> None:
    """Run a full AI code review and save the Markdown report."""
    root = _require_path(path)

    diff_content = ""
    if diff:
        diff_path = Path(diff)
        if diff_path.exists():
            diff_content = diff_path.read_text(encoding="utf-8")
        else:
            diff_content = diff

    asyncio.run(_run_review(str(root), diff_content, output, no_educator))


async def _run_review(repo_path: str, pr_diff: str, output: str, skip_educator: bool) -> None:
    from reviewbot.indexer.codebase_indexer import CodebaseIndexer
    from reviewbot.persistence import repository
    from reviewbot.persistence.database import init_db
    from reviewbot.review.pipeline import build_pipeline

    await init_db()
    console.print(f"[bold cyan]Reviewing:[/bold cyan] {repo_path}")

    indexer = CodebaseIndexer()
    with console.status("[bold green]Indexing codebase...[/bold green]"):
        index = indexer.index(repo_path)

    console.print(f"  [dim]Indexed {len(index.files)} files, {index.total_findings} AST findings[/dim]")

    pipeline = build_pipeline(skip_educator=skip_educator)
    initial_state = {
        "repo_path": repo_path,
        "pr_diff": pr_diff,
        "codebase_index": index,
        "review_id": "",
        "architect_findings": [],
        "quality_findings": [],
        "performance_findings": [],
        "test_findings": [],
        "merged_findings": [],
        "enriched_findings": [],
        "review_summary": None,
        "final_review_markdown": "",
        "stage": "init",
        "errors": [],
    }

    with console.status("[bold green]Running AI review agents...[/bold green]"):
        result = await pipeline.ainvoke(initial_state)

    summary = result.get("review_summary")
    findings = result.get("enriched_findings") or result.get("merged_findings", [])
    markdown = result.get("final_review_markdown", "")

    if summary:
        table = Table(title="Review Summary")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="green")
        table.add_row("Recommendation", summary.recommendation)
        table.add_row("Total Findings", str(summary.total_findings))
        for sev, count in summary.by_severity.items():
            if count:
                table.add_row(f"  {sev.title()}", str(count))
        console.print(table)

        try:
            await repository.save_review(summary, findings, markdown)
            console.print("[dim]Review saved to database[/dim]")
        except Exception as e:
            console.print(f"[yellow]Warning: Could not save to database: {e}[/yellow]")

    out_path = Path(output)
    out_path.write_text(markdown, encoding="utf-8")
    console.print(f"\n[bold green]Report saved:[/bold green] {out_path.resolve()}")


@app.command()
def stats(
    path: str = typer.Argument(..., help="Path to the codebase"),
) -> None:
    """Show statistics for a previously indexed codebase."""
    root = _require_path(path)

    from reviewbot.indexer.codebase_indexer import CodebaseIndexer

    indexer = CodebaseIndexer()
    with console.status("Computing stats..."):
        index = indexer.index(str(root))

    table = Table(title=f"Codebase Stats: {root.name}")
    table.add_column("File", style="cyan", no_wrap=True)
    table.add_column("Lines", justify="right")
    table.add_column("CC", justify="right")
    table.add_column("MI", justify="right")
    table.add_column("Findings", justify="right")

    for fm in sorted(index.files, key=lambda x: len(x.ast_findings), reverse=True)[:20]:
        name = Path(fm.path).name
        table.add_row(
            name,
            str(fm.lines),
            str(fm.cyclomatic_complexity),
            str(fm.maintainability_index),
            str(len(fm.ast_findings)),
        )

    console.print(table)


if __name__ == "__main__":
    app()
