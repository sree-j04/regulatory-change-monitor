"""
Database models for the Regulatory Change Monitor.
Uses SQLAlchemy ORM with SQLite (easily swappable to PostgreSQL).
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import (
    create_engine, Column, Integer, String, Text, DateTime,
    Float, Boolean, ForeignKey, Enum as SAEnum
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
import enum
import os
from dotenv import load_dotenv

load_dotenv()

Base = declarative_base()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./data/regulatory_monitor.db")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# ── Enums ────────────────────────────────────────────────────────────────────

class RegulatoryStatus(str, enum.Enum):
    PROPOSED    = "Proposed"
    FINAL       = "Final"
    EFFECTIVE   = "Effective"
    SUPERSEDED  = "Superseded"
    WITHDRAWN   = "Withdrawn"


class Severity(str, enum.Enum):
    CRITICAL = "Critical"
    HIGH     = "High"
    MEDIUM   = "Medium"
    LOW      = "Low"


class GapStatus(str, enum.Enum):
    OPEN        = "Open"
    IN_PROGRESS = "In Progress"
    REMEDIATED  = "Remediated"
    ACCEPTED    = "Accepted"


# ── Core Models ──────────────────────────────────────────────────────────────

class RegulatoryUpdate(Base):
    """A scraped regulatory update from an official source."""
    __tablename__ = "regulatory_updates"

    id              = Column(Integer, primary_key=True, index=True)
    source          = Column(String(100), nullable=False)          # e.g., "Federal Reserve", "SEC"
    source_url      = Column(String(500))
    title           = Column(String(500), nullable=False)
    summary         = Column(Text)
    full_text       = Column(Text)
    regulation_id   = Column(String(100))                          # e.g., "Reg W", "Basel III"
    regulation_type = Column(String(100))                          # e.g., "Prudential", "AML", "Consumer"
    status          = Column(SAEnum(RegulatoryStatus), default=RegulatoryStatus.PROPOSED)
    published_date  = Column(DateTime)
    effective_date  = Column(DateTime)
    scraped_at      = Column(DateTime, default=datetime.utcnow)
    ai_summary      = Column(Text)                                 # Claude-generated summary
    ai_impact       = Column(Text)                                 # Claude-generated impact analysis
    embedding_id    = Column(String(100))                          # For vector similarity

    control_mappings = relationship("ControlMapping", back_populates="regulation")
    compliance_gaps  = relationship("ComplianceGap",  back_populates="regulation")


class Control(Base):
    """An internal compliance control (your control library)."""
    __tablename__ = "controls"

    id              = Column(Integer, primary_key=True, index=True)
    control_id      = Column(String(50), unique=True, nullable=False)  # e.g., "CTR-001"
    name            = Column(String(300), nullable=False)
    description     = Column(Text)
    category        = Column(String(100))    # e.g., "Capital Adequacy", "Liquidity", "AML"
    owner           = Column(String(100))    # Team/person responsible
    framework       = Column(String(100))    # e.g., "Basel III", "SOX", "COSO"
    last_reviewed   = Column(DateTime)
    is_active       = Column(Boolean, default=True)

    control_mappings = relationship("ControlMapping", back_populates="control")
    compliance_gaps  = relationship("ComplianceGap",  back_populates="control")


class ControlMapping(Base):
    """Maps a regulatory update to one or more controls (AI-generated)."""
    __tablename__ = "control_mappings"

    id              = Column(Integer, primary_key=True, index=True)
    regulation_id   = Column(Integer, ForeignKey("regulatory_updates.id"))
    control_id      = Column(Integer, ForeignKey("controls.id"))
    relevance_score = Column(Float)          # 0.0 – 1.0, AI confidence
    mapping_reason  = Column(Text)           # AI explanation
    mapped_at       = Column(DateTime, default=datetime.utcnow)
    is_confirmed    = Column(Boolean, default=False)  # Human review flag

    regulation = relationship("RegulatoryUpdate", back_populates="control_mappings")
    control    = relationship("Control",           back_populates="control_mappings")


class ComplianceGap(Base):
    """A compliance gap flagged by the AI between a regulation and current controls."""
    __tablename__ = "compliance_gaps"

    id              = Column(Integer, primary_key=True, index=True)
    regulation_id   = Column(Integer, ForeignKey("regulatory_updates.id"))
    control_id      = Column(Integer, ForeignKey("controls.id"))
    gap_description = Column(Text, nullable=False)
    severity        = Column(SAEnum(Severity), default=Severity.MEDIUM)
    status          = Column(SAEnum(GapStatus), default=GapStatus.OPEN)
    remediation_rec = Column(Text)           # AI remediation suggestion
    identified_at   = Column(DateTime, default=datetime.utcnow)
    due_date        = Column(DateTime)
    resolved_at     = Column(DateTime)
    notes           = Column(Text)

    regulation = relationship("RegulatoryUpdate", back_populates="compliance_gaps")
    control    = relationship("Control",           back_populates="compliance_gaps")


# ── Helpers ──────────────────────────────────────────────────────────────────

def init_db():
    """Create all tables."""
    os.makedirs("data", exist_ok=True)
    Base.metadata.create_all(bind=engine)


def get_db():
    """FastAPI dependency – yields a DB session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()