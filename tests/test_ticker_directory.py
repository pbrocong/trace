from traceapp.clients import ticker_directory
from traceapp.main import app
from fastapi.testclient import TestClient


def test_search_matches_by_name():
    out = ticker_directory.search("삼성전자")
    assert any(r["code"] == "005930" and r["name"] == "삼성전자" for r in out)


def test_search_partial_and_prefix_ranking():
    out = ticker_directory.search("삼성", limit=10)
    names = [r["name"] for r in out]
    assert "삼성전자" in names
    # 모든 결과가 검색어를 포함
    assert all("삼성" in n or "삼성" in r["code"] for n, r in zip(names, out))


def test_resolve_name_to_code():
    assert ticker_directory.resolve("삼성전자") == "005930"
    assert ticker_directory.resolve("카카오") == "035720"


def test_resolve_passes_through_6digit_code():
    # 디렉터리에 없어도 6자리 코드는 그대로 통과 (pykrx 폴백 대상)
    assert ticker_directory.resolve("999999") == "999999"
    assert ticker_directory.resolve("") is None


def test_name_of_known_code():
    assert ticker_directory.name_of("000660") == "SK하이닉스"


def test_tickers_endpoint_returns_matches():
    client = TestClient(app)
    resp = client.get("/tickers", params={"q": "카카오"})
    assert resp.status_code == 200
    data = resp.json()
    assert any(r["code"] == "035720" for r in data)


def test_tickers_endpoint_empty_query():
    client = TestClient(app)
    resp = client.get("/tickers", params={"q": ""})
    assert resp.status_code == 200
    assert resp.json() == []
