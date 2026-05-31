from sqlalchemy import (
    Column, Integer, String, Numeric, DateTime, Text, ForeignKey, Boolean, JSON
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from traceapp.db import Base

# Single source of truth: SQLAlchemy picks JSONB on PostgreSQL, JSON elsewhere (SQLite tests).
JSONType = JSON().with_variant(JSONB(), "postgresql")

class Trade(Base):
    __tablename__ = "trades"
    id = Column(Integer, primary_key=True)
    ticker = Column(String(10), nullable=False)
    trade_type = Column(String(4), nullable=False)
    price = Column(Numeric(12, 2), nullable=False)
    quantity = Column(Integer, nullable=False)
    traded_at = Column(DateTime(timezone=True), nullable=False)
    reason_memo = Column(Text)
    emotion_tag = Column(String(20))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class BiasAudit(Base):
    __tablename__ = "bias_audits"
    id = Column(Integer, primary_key=True)
    trade_id = Column(Integer, ForeignKey("trades.id"))
    bias_types = Column(JSONType)
    bias_score = Column(Numeric(4, 2))
    agent_verdicts = Column(JSONType)
    final_verdict = Column(Text)
    improvement_memo = Column(Text)
    conflict = Column(Boolean, default=False)
    audited_at = Column(DateTime(timezone=True), server_default=func.now())

class WatchlistNote(Base):
    __tablename__ = "watchlist_notes"
    id = Column(Integer, primary_key=True)
    ticker = Column(String(10), nullable=False)
    note = Column(Text)
    tagged_at = Column(DateTime(timezone=True), server_default=func.now())

class MarketCache(Base):
    __tablename__ = "market_cache"
    ticker = Column(String(10), primary_key=True)
    current_price = Column(Numeric(12, 2))
    high_52w = Column(Numeric(12, 2))
    low_52w = Column(Numeric(12, 2))
    per = Column(Numeric(6, 2))
    pbr = Column(Numeric(6, 2))
    volume_ratio = Column(Numeric(6, 2))
    cached_at = Column(DateTime(timezone=True), server_default=func.now())
