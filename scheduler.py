"""
APScheduler-based background job runner.
Runs the pipeline every N hours (configured via SCRAPE_INTERVAL_HOURS in .env).

Start with:
    python scheduler.py
"""

import os
import signal
import sys
from datetime import datetime

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger
from dotenv import load_dotenv
from loguru import logger
from rich.console import Console

from src.models.database import init_db
from src.models.seed_data import seed_controls
from src.processors.pipeline import run_pipeline

load_dotenv()

console = Console()
INTERVAL_HOURS = int(os.getenv("SCRAPE_INTERVAL_HOURS", 6))


def scheduled_job():
    logger.info(f"Scheduled pipeline run started at {datetime.utcnow().isoformat()}")
    try:
        summary = run_pipeline()
        logger.info(f"Scheduled run complete: {summary}")
    except Exception as e:
        logger.error(f"Scheduled run failed: {e}")


def main():
    console.print("[bold green]Regulatory Change Monitor — Scheduler[/bold green]")
    console.print(f"Pipeline will run every [bold]{INTERVAL_HOURS}[/bold] hours.\n")

    # One-time setup
    init_db()
    seed_controls()

    # Run once immediately on startup
    console.print("[yellow]Running initial pipeline...[/yellow]")
    scheduled_job()

    # Schedule recurring runs
    scheduler = BlockingScheduler(timezone="UTC")
    scheduler.add_job(
        scheduled_job,
        trigger=IntervalTrigger(hours=INTERVAL_HOURS),
        id="pipeline_job",
        name="Regulatory Pipeline",
        replace_existing=True,
    )

    def shutdown(signum, frame):
        console.print("\n[red]Shutting down scheduler...[/red]")
        scheduler.shutdown(wait=False)
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    console.print(f"[green]Scheduler running. Next run in {INTERVAL_HOURS} hours.[/green]")
    scheduler.start()


if __name__ == "__main__":
    main()