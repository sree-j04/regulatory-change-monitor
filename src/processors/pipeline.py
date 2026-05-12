"""
Pipeline orchestrator.
Ties together: scraping → AI analysis → persistence → gap reporting.

Run manually:
    python -m src.processors.pipeline

Or imported by the scheduler.
"""

import json
from datetime import datetime
from typing import Optional
from loguru import logger
from sqlalchemy.orm import Session

from src.scrapers.regulatory_scrapers import scrape_all
from src.processors.ai_processor import run_full_analysis
from src.models.database import (
    SessionLocal, init_db,
    RegulatoryUpdate, Control, ControlMapping, ComplianceGap,
    RegulatoryStatus, Severity, GapStatus,
)


# ── Helpers ──────────────────────────────────────────────────────────────────

def _get_or_create_regulation(db: Session, item: dict) -> Optional[RegulatoryUpdate]:
    """Return existing DB record or create a new one (deduplicate by URL)."""
    url = item.get("source_url", "")
    if url:
        existing = db.query(RegulatoryUpdate).filter_by(source_url=url).first()
        if existing:
            return None  # Already processed

    reg = RegulatoryUpdate(
        source          = item.get("source", "Unknown"),
        source_url      = url,
        title           = item.get("title", "Untitled"),
        summary         = item.get("summary", ""),
        full_text       = item.get("full_text", ""),
        regulation_type = item.get("regulation_type", ""),
        status          = RegulatoryStatus.PROPOSED,
        published_date  = item.get("published_date"),
        ai_summary      = item.get("ai_summary", ""),
        ai_impact       = json.dumps({
            "impact_level":        item.get("impact_level", "Medium"),
            "impact_rationale":    item.get("impact_rationale", ""),
            "primary_risk_areas":  item.get("primary_risk_areas", []),
            "estimated_effort":    item.get("estimated_effort", ""),
            "recommended_actions": item.get("recommended_actions", []),
        }),
    )
    db.add(reg)
    db.flush()  # Get the ID
    return reg


def _save_mappings(db: Session, reg: RegulatoryUpdate, mappings: list[dict], controls_by_cid: dict):
    """Persist control mappings to DB."""
    for m in mappings:
        cid    = m.get("control_id")
        ctrl   = controls_by_cid.get(cid)
        if not ctrl:
            continue
        mapping = ControlMapping(
            regulation_id   = reg.id,
            control_id      = ctrl.id,
            relevance_score = m.get("relevance_score", 0.0),
            mapping_reason  = m.get("reason", ""),
        )
        db.add(mapping)


def _save_gaps(db: Session, reg: RegulatoryUpdate, gaps: list[dict], controls_by_cid: dict):
    """Persist compliance gaps to DB."""
    severity_map = {
        "Critical": Severity.CRITICAL,
        "High":     Severity.HIGH,
        "Medium":   Severity.MEDIUM,
        "Low":      Severity.LOW,
    }
    for g in gaps:
        cid  = g.get("control_id")
        ctrl = controls_by_cid.get(cid)
        gap  = ComplianceGap(
            regulation_id   = reg.id,
            control_id      = ctrl.id if ctrl else None,
            gap_description = g.get("gap_description", ""),
            severity        = severity_map.get(g.get("severity", "Medium"), Severity.MEDIUM),
            status          = GapStatus.OPEN,
            remediation_rec = g.get("remediation", ""),
        )
        db.add(gap)


# ── Main Pipeline ─────────────────────────────────────────────────────────────

def run_pipeline(limit: Optional[int] = None, dry_run: bool = False) -> dict:
    """
    Full pipeline:
      1. Scrape all regulatory sources
      2. Deduplicate against DB
      3. Run AI analysis on new items
      4. Persist to DB

    Args:
        limit:   Process at most this many new items (useful for testing).
        dry_run: Scrape and analyze but do NOT write to DB.

    Returns:
        Summary dict with counts.
    """
    init_db()
    start = datetime.utcnow()
    logger.info("=" * 60)
    logger.info(f"Pipeline started at {start.isoformat()}")

    # ── Load controls ───────────────────────────────────────────────
    db = SessionLocal()
    try:
        controls_orm = db.query(Control).filter_by(is_active=True).all()
        controls = [{
            "control_id":  c.control_id,
            "name":        c.name,
            "description": c.description,
            "category":    c.category,
            "framework":   c.framework,
            "_id":         c.id,
        } for c in controls_orm]
        controls_by_cid = {c["control_id"]: c for c in controls}
        controls_by_cid_orm = {c.control_id: c for c in controls_orm}
        logger.info(f"Loaded {len(controls)} active controls from DB.")
    finally:
        db.close()

    # ── Scrape ──────────────────────────────────────────────────────
    logger.info("Scraping regulatory sources...")
    raw_items = scrape_all()
    logger.info(f"Scraped {len(raw_items)} total items.")

    # ── Deduplicate against DB ──────────────────────────────────────
    db = SessionLocal()
    try:
        existing_urls = {
            r.source_url for r in db.query(RegulatoryUpdate.source_url).all()
            if r.source_url
        }
    finally:
        db.close()

    new_items = [
        i for i in raw_items
        if not i.get("source_url") or i["source_url"] not in existing_urls
    ]
    logger.info(f"New items (not in DB): {len(new_items)}")

    if limit:
        new_items = new_items[:limit]
        logger.info(f"Limiting to {limit} items for this run.")

    # ── AI Analysis & Persistence ────────────────────────────────────
    processed = 0
    errors    = 0
    gaps_total = 0

    for item in new_items:
        try:
            # AI enrichment
            enriched = run_full_analysis(item, controls)

            if dry_run:
                logger.info(f"  [DRY RUN] Would save: {enriched.get('title', '')[:60]}")
                processed += 1
                continue

            # Persist
            db = SessionLocal()
            try:
                reg = _get_or_create_regulation(db, enriched)
                if reg is None:
                    continue  # Race condition — already exists

                _save_mappings(db, reg, enriched.get("control_mappings", []), controls_by_cid_orm)
                _save_gaps(db, reg, enriched.get("compliance_gaps", []), controls_by_cid_orm)

                db.commit()
                gaps_total += len(enriched.get("compliance_gaps", []))
                processed += 1
            except Exception as e:
                db.rollback()
                logger.error(f"DB error for '{item.get('title', '')}': {e}")
                errors += 1
            finally:
                db.close()

        except Exception as e:
            logger.error(f"Pipeline error for '{item.get('title', '')}': {e}")
            errors += 1

    elapsed = (datetime.utcnow() - start).total_seconds()
    summary = {
        "started_at":      start.isoformat(),
        "elapsed_seconds": round(elapsed, 1),
        "scraped":         len(raw_items),
        "new_items":       len(new_items),
        "processed":       processed,
        "errors":          errors,
        "gaps_identified": gaps_total,
    }
    logger.info(f"Pipeline complete: {summary}")
    return summary


if __name__ == "__main__":
    import sys
    limit   = int(sys.argv[1]) if len(sys.argv) > 1 else None
    dry_run = "--dry-run" in sys.argv
    run_pipeline(limit=limit, dry_run=dry_run)