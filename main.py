"""
CLI for the Regulatory Change Monitor.

Usage:
    python main.py setup
    python main.py run
    python main.py run --limit 5
    python main.py run --dry-run
    python main.py dashboard
    python main.py stats
    python main.py gaps
    python main.py gaps --severity Critical
    python main.py export
"""

import sys
import os
import json
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from dotenv import load_dotenv

load_dotenv()
console = Console()


def cmd_setup():
    from src.models.database import init_db
    from src.models.seed_data import seed_controls
    console.print(Panel("[bold green]Setting up Regulatory Change Monitor...[/bold green]"))
    init_db()
    console.print("✓ Database initialized")
    seed_controls()
    console.print("✓ Control library seeded")
    console.print("\n[bold]Next steps:[/bold]")
    console.print("  1. Add your ANTHROPIC_API_KEY to .env")
    console.print("  2. Run: [cyan]python main.py run --limit 5[/cyan] (test run)")
    console.print("  3. Run: [cyan]python main.py dashboard[/cyan] (view results)")


def cmd_run(limit=None, dry_run=False):
    from src.processors.pipeline import run_pipeline
    console.print(Panel("[bold cyan]Running Regulatory Pipeline...[/bold cyan]"))
    summary = run_pipeline(limit=limit, dry_run=dry_run)
    table = Table(title="Pipeline Summary", show_header=True)
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")
    for k, v in summary.items():
        table.add_row(k.replace("_", " ").title(), str(v))
    console.print(table)


def cmd_dashboard():
    console.print(Panel("[bold magenta]Starting Dashboard on http://localhost:8050[/bold magenta]"))
    env = os.environ.copy()
    env["PYTHONPATH"] = os.path.dirname(os.path.abspath(__file__))
    import subprocess
    subprocess.run([sys.executable, "dashboard/app.py"], env=env)


def cmd_stats():
    from src.models.database import SessionLocal, RegulatoryUpdate, ComplianceGap, Control, ControlMapping, GapStatus, Severity
    from sqlalchemy import func
    db = SessionLocal()
    try:
        total_regs  = db.query(RegulatoryUpdate).count()
        total_gaps  = db.query(ComplianceGap).count()
        open_gaps   = db.query(ComplianceGap).filter_by(status=GapStatus.OPEN).count()
        critical    = db.query(ComplianceGap).filter_by(severity=Severity.CRITICAL).count()
        total_ctrl  = db.query(Control).count()
        total_maps  = db.query(ControlMapping).count()
        table = Table(title="Database Statistics", show_header=True)
        table.add_column("Metric", style="cyan")
        table.add_column("Count", style="bold green", justify="right")
        table.add_row("Total Regulations Tracked", str(total_regs))
        table.add_row("Total Compliance Gaps",      str(total_gaps))
        table.add_row("Open Gaps",                  str(open_gaps))
        table.add_row("Critical Gaps",              str(critical))
        table.add_row("Controls in Library",        str(total_ctrl))
        table.add_row("Control Mappings Created",   str(total_maps))
        console.print(table)
    finally:
        db.close()


def cmd_gaps(severity=None):
    from src.models.database import SessionLocal, ComplianceGap, GapStatus, Severity as SevEnum
    db = SessionLocal()
    try:
        q = db.query(ComplianceGap).filter_by(status=GapStatus.OPEN)
        if severity:
            sev_map = {
                "critical": SevEnum.CRITICAL,
                "high":     SevEnum.HIGH,
                "medium":   SevEnum.MEDIUM,
                "low":      SevEnum.LOW,
            }
            sev_val = sev_map.get(severity.lower())
            if sev_val:
                q = q.filter_by(severity=sev_val)
        results = q.order_by(ComplianceGap.identified_at.desc()).all()
        if not results:
            console.print("[green]No open gaps found![/green]")
            return
        table = Table(title=f"Open Compliance Gaps ({len(results)})", show_header=True, show_lines=True)
        table.add_column("Control",      style="cyan",   width=10)
        table.add_column("Severity",     style="yellow", width=10)
        table.add_column("Gap Description",              width=45)
        table.add_column("Remediation",                  width=40)
        sev_styles = {"Critical": "bold red", "High": "yellow", "Medium": "blue", "Low": "green"}
        for g in results:
            table.add_row(
                g.control.control_id if g.control else "N/A",
                f"[{sev_styles.get(g.severity.value, 'white')}]{g.severity.value}[/]",
                g.gap_description[:180],
                (g.remediation_rec or "")[:160],
            )
        console.print(table)
    finally:
        db.close()


def cmd_export(output="data/compliance_gaps_export.xlsx"):
    import pandas as pd
    from src.models.database import SessionLocal, ComplianceGap, RegulatoryUpdate
    db = SessionLocal()
    try:
        gap_rows = []
        for g in db.query(ComplianceGap).all():
            gap_rows.append({
                "Control ID":      g.control.control_id if g.control else "N/A",
                "Control Name":    g.control.name if g.control else "N/A",
                "Regulation":      g.regulation.title if g.regulation else "N/A",
                "Source":          g.regulation.source if g.regulation else "N/A",
                "Severity":        g.severity.value if g.severity else "",
                "Status":          g.status.value if g.status else "",
                "Gap Description": g.gap_description,
                "Remediation":     g.remediation_rec or "",
                "Identified":      str(g.identified_at)[:10] if g.identified_at else "",
            })
        reg_rows = []
        for r in db.query(RegulatoryUpdate).all():
            impact = {}
            if r.ai_impact:
                try:
                    impact = json.loads(r.ai_impact)
                except Exception:
                    pass
            reg_rows.append({
                "Title":        r.title,
                "Source":       r.source,
                "Type":         r.regulation_type,
                "Status":       r.status.value if r.status else "",
                "Published":    str(r.published_date)[:10] if r.published_date else "",
                "Impact Level": impact.get("impact_level", ""),
                "AI Summary":   r.ai_summary or "",
                "URL":          r.source_url or "",
            })
        os.makedirs(os.path.dirname(output), exist_ok=True)
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            pd.DataFrame(gap_rows).to_excel(writer, sheet_name="Compliance Gaps",    index=False)
            pd.DataFrame(reg_rows).to_excel(writer, sheet_name="Regulatory Updates", index=False)
        console.print(f"[green]Exported to {output}[/green]")
    finally:
        db.close()


def print_help():
    console.print("""
[bold]Regulatory Change Monitor[/bold]

[cyan]Commands:[/cyan]
  python main.py setup                        Initialize DB and seed controls
  python main.py run                          Run full pipeline
  python main.py run --limit 5               Process only 5 new items
  python main.py run --dry-run               Analyze without saving to DB
  python main.py dashboard                   Launch visual dashboard
  python main.py stats                       Show database statistics
  python main.py gaps                        List all open compliance gaps
  python main.py gaps --severity Critical    Filter gaps by severity
  python main.py export                      Export gaps to Excel
""")


if __name__ == "__main__":
    args = sys.argv[1:]

    if not args or args[0] in ("--help", "-h", "help"):
        print_help()

    elif args[0] == "setup":
        cmd_setup()

    elif args[0] == "run":
        limit   = None
        dry_run = False
        if "--limit" in args:
            idx   = args.index("--limit")
            limit = int(args[idx + 1])
        if "--dry-run" in args:
            dry_run = True
        cmd_run(limit=limit, dry_run=dry_run)

    elif args[0] == "dashboard":
        cmd_dashboard()

    elif args[0] == "stats":
        cmd_stats()

    elif args[0] == "gaps":
        severity = None
        if "--severity" in args:
            idx      = args.index("--severity")
            severity = args[idx + 1]
        cmd_gaps(severity=severity)

    elif args[0] == "export":
        output = "data/compliance_gaps_export.xlsx"
        if "--output" in args:
            idx    = args.index("--output")
            output = args[idx + 1]
        cmd_export(output=output)

    else:
        console.print(f"[red]Unknown command: {args[0]}[/red]")
        print_help()