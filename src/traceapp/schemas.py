from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict

class TradeCreate(BaseModel):
    ticker: str
    trade_type: Literal["BUY", "SELL"]
    price: Decimal
    quantity: int
    traded_at: datetime
    reason_memo: Optional[str] = None
    emotion_tag: Optional[Literal["FOMO", "CONFIDENT", "ANXIOUS", "NEUTRAL"]] = None

class TradeOut(TradeCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)

class AuditOut(BaseModel):
    trade_id: int
    bias_types: list[str]
    bias_score: float
    final_verdict: str
    model_config = ConfigDict(from_attributes=True)
