from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from traceapp.db import get_db
from traceapp.models import Trade
from traceapp.schemas import TradeCreate, TradeOut

router = APIRouter(prefix="/trades", tags=["trades"])

@router.post("", response_model=TradeOut, status_code=status.HTTP_201_CREATED)
def create_trade(payload: TradeCreate, db: Session = Depends(get_db)):
    trade = Trade(**payload.model_dump())
    db.add(trade)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(trade)
    return trade

@router.get("", response_model=list[TradeOut])
def list_trades(db: Session = Depends(get_db)):
    return db.query(Trade).order_by(Trade.traded_at.desc()).all()
