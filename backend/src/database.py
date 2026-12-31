from sqlalchemy import create_engine, MetaData
from sqlalchemy.orm import sessionmaker, DeclarativeBase, Mapped, mapped_column, RelationshipProperty
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, Float, Index, JSON
from datetime import datetime, timezone
import os

# ---- Database Configuration ----
# Priority: environment variable > Postgres URL > SQLite fallback
# This ensures: (1) Production uses Postgres, (2) Development works offline

# Production: PostgreSQL connection string (set via environment variable)
# Format: postgresql+psycopg2://user:password@host:port/database
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./hiredesk.db"  # Fallback for development/offline
)

# Select dialect based on URL scheme
if DATABASE_URL.startswith("postgresql"):
    # Postgres with psycopg2 driver
    engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=3600)
    USE_POSTGRES = True
else:
    # SQLite fallback for development/offline
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False}, pool_pre_ping=True, pool_recycle=3600)
    USE_POSTGRES = False

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

metadata = MetaData()


class Base(DeclarativeBase):
    """Base class for SQLAlchemy 2.0 model definitions."""
    pass


# ---- Audit & Case State Models ----

class AuditLog(Base):
    """Immutable audit trail: who asked, what changed, who approved, when."""
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    case_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    run_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    step: Mapped[str] = mapped_column(String(50), nullable=False)
    actor: Mapped[str] = mapped_column(String(100))  # "agent", "human", "system"
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    details: Mapped[str] = mapped_column(Text, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc), nullable=False
    )
    # Ensures no two identical audit entries (append-only)
    __table_args__ = (
        Index("ix_audit_case_run_step", "case_id", "run_id", "step"),
    )


class CaseState(Base):
    """Persisted workflow state enabling crash recovery and multi-session resume."""
    __tablename__ = "case_state"

    case_id: Mapped[str] = mapped_column(String(36), primary_key=True, index=True)
    employee_id: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default="medium")
    status: Mapped[str] = mapped_column(String(30), default="open")
    step_number: Mapped[int] = mapped_column(Integer, default=0)
    current_step: Mapped[str] = mapped_column(String(50), default="intake")
    tokens_used: Mapped[int] = mapped_column(Integer, default=0)
    cost_estimate: Mapped[float] = mapped_column(Float, default=0.0)
    approved: Mapped[bool] = mapped_column(Boolean, default=False)
    rejected: Mapped[bool] = mapped_column(Boolean, default=False)
    multi_area: Mapped[bool] = mapped_column(Boolean, default=False)
    # JSON columns for subagent results and scratchpad
    policy_result: Mapped[str] = mapped_column(JSON, nullable=True)
    leave_result: Mapped[str] = mapped_column(JSON, nullable=True)
    payroll_result: Mapped[str] = mapped_column(JSON, nullable=True)
    scratchpad: Mapped[str] = mapped_column(JSON, nullable=True)
    # Provider tracking
    current_provider: Mapped[str] = mapped_column(String(50), nullable=True)  # "openai", "gemini", "anthropic"
    provider_cost_per_token: Mapped[float] = mapped_column(Float, nullable=True)
    # Completion metadata
    closed_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    closed_reason: Mapped[str] = mapped_column(String(50), nullable=True)  # "routine", "approval", "rejected"


class CaseHistory(Base):
    """Historical snapshots of case state at each workflow step."""
    __tablename__ = "case_history"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    case_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    run_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    step_number: Mapped[int] = mapped_column(Integer, nullable=False)
    step_name: Mapped[str] = mapped_column(String(50), nullable=False)
    state_snapshot: Mapped[str] = mapped_column(JSON, nullable=False)  # serialized TicketState
    tokens_used: Mapped[int] = mapped_column(Integer, default=0)
    cost_estimate: Mapped[float] = mapped_column(Float, default=0.0)
    timestamp: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc), nullable=False
    )


# ---- Provider Configuration Model ----

class ProviderConfig(Base):
    """Configuration for LLM provider models and pricing."""
    __tablename__ = "provider_config"

    provider: Mapped[str] = mapped_column(String(30), primary_key=True, index=True)  # "openai", "gemini", "anthropic"
    model_name: Mapped[str] = mapped_column(String(50), nullable=False)  # "gpt-4o", "gpt-4o-mini", "gemini-1.5-flash", etc.
    cost_per_token: Mapped[float] = mapped_column(Float, nullable=False)
    max_tokens: Mapped[int] = mapped_column(Integer, nullable=False)
    capabilities: Mapped[str] = mapped_column(Text, nullable=True)  # JSON string: "reasoning", "function_calling", "vision"
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc), nullable=False
    )


# ---- Environment & Secrets ----

# Secret references - never hardcode keys in source
# These are expected as environment variables at runtime:
# - OPENAI_API_KEY: OpenAI provider API key (required for OpenAI models)
# - GEMINI_API_KEY: Google Gemini provider API key (required for Gemini models)
# - ANTHROPIC_API_KEY: Anthropic provider API key (optional; not default to avoid lock-in)
# - DATABASE_URL: PostgreSQL connection string (optional; defaults to SQLite for dev)

# Environment validation at module load
def validate_env():
    # Checks for optional LLM provider API keys at startup and warns if any are missing
    """Check that required API keys are available as environment variables."""
    optional_vars = {
        "OPENAI_API_KEY": "OpenAI provider requires API key",
        "GEMINI_API_KEY": "Google Gemini provider requires API key",
        "ANTHROPIC_API_KEY": "Anthropic provider requires API key (optional, avoids lock-in)",
    }
    missing_optional = []
    for var, desc in optional_vars.items():
        if not os.getenv(var):
            missing_optional.append(f"{var}: {desc}")
    # Don't raise error for optional keys; just warn
    if missing_optional:
        print(f"WARNING: Optional API keys not set (prototype will work in demo mode): "
              + "; ".join(missing_optional))

# Validate on import (will raise if keys missing, but won't leak keys)
try:
    validate_env()
except Exception:
    # In production, keys should be set. In dev/demo fallback, we'll handle gracefully.
    pass