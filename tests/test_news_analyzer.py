from traceapp.agents.news_analyzer import NewsAnalyzer


class FakeNaver:
    def __init__(self, items):
        self._items = items
        self.queries = []

    async def search(self, query, display=5):
        self.queries.append(query)
        return self._items


class FakeClova:
    def __init__(self, response):
        self._response = response
        self.calls = []

    async def chat(self, model, system, user, max_tokens=512):
        self.calls.append((system, user))
        return self._response


async def test_news_analyzer_returns_sentiment():
    naver = FakeNaver([
        {"title": "삼성전자 신고가 경신", "description": "AI 수요 급증", "link": "http://a"},
        {"title": "외국인 순매수 지속", "description": "긍정적 전망", "link": "http://b"},
    ])
    clova = FakeClova(
        '{"news_summary": "AI 수요로 강세", "sentiment_score": 0.8, "sentiment_label": "POSITIVE"}'
    )
    analyzer = NewsAnalyzer(naver, clova)
    result = await analyzer.analyze("삼성전자")
    assert result["sentiment_label"] == "POSITIVE"
    assert result["sentiment_score"] == 0.8
    assert result["article_count"] == 2
    assert "AI" in result["news_summary"]
    # summary+sentiment must be a single CLOVA call (efficiency decision)
    assert len(clova.calls) == 1
    # 화면 표시용 헤드라인(제목+링크)도 함께 반환
    assert result["headlines"][0]["title"] == "삼성전자 신고가 경신"
    assert result["headlines"][0]["link"] == "http://a"
    assert len(result["headlines"]) == 2


async def test_news_analyzer_empty_on_no_articles():
    naver = FakeNaver([])
    clova = FakeClova('{"sentiment_score": 0.5}')
    analyzer = NewsAnalyzer(naver, clova)
    result = await analyzer.analyze("없는종목")
    assert result == {}
    # no point calling the LLM when there are no articles
    assert clova.calls == []


async def test_news_analyzer_defaults_on_garbage_llm():
    naver = FakeNaver([{"title": "제목", "description": "내용"}])
    clova = FakeClova("판단 불가")
    analyzer = NewsAnalyzer(naver, clova)
    result = await analyzer.analyze("종목")
    assert result["sentiment_score"] == 0.0
    assert result["sentiment_label"] == "NEUTRAL"


async def test_news_analyzer_clamps_invalid_values():
    naver = FakeNaver([{"title": "t", "description": "d"}])
    clova = FakeClova('{"sentiment_score": "bad", "sentiment_label": "WEIRD"}')
    analyzer = NewsAnalyzer(naver, clova)
    result = await analyzer.analyze("종목")
    assert result["sentiment_score"] == 0.0
    assert result["sentiment_label"] == "NEUTRAL"
