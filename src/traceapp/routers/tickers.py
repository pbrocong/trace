from fastapi import APIRouter
from traceapp.clients import ticker_directory

router = APIRouter(prefix="/tickers", tags=["tickers"])


@router.get("")
def search_tickers(q: str = "", limit: int = 8) -> list[dict]:
    """종목명/코드 자동완성 검색 — 입력 폼에서 호출."""
    return ticker_directory.search(q, limit=limit)
