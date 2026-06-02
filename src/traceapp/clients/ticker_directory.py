"""주요 KOSPI/KOSDAQ 종목 이름↔코드 디렉터리 (오프라인 내장).

KRX 전체 종목 목록 엔드포인트가 이 환경에서 차단되어 있어, 데모/실사용에서
입력될 만한 주요 종목을 내장한다. 코드는 pykrx get_market_ticker_name 으로
정확성을 검증했다(tests/test_ticker_directory.py). 목록에 없는 종목은 6자리
코드 직접입력으로 폴백한다.
"""
from __future__ import annotations

# (code, name, market)
TICKERS: list[tuple[str, str, str]] = [
    ("005930", "삼성전자", "KOSPI"),
    ("000660", "SK하이닉스", "KOSPI"),
    ("373220", "LG에너지솔루션", "KOSPI"),
    ("207940", "삼성바이오로직스", "KOSPI"),
    ("005380", "현대차", "KOSPI"),
    ("000270", "기아", "KOSPI"),
    ("005490", "POSCO홀딩스", "KOSPI"),
    ("035420", "NAVER", "KOSPI"),
    ("035720", "카카오", "KOSPI"),
    ("051910", "LG화학", "KOSPI"),
    ("006400", "삼성SDI", "KOSPI"),
    ("068270", "셀트리온", "KOSPI"),
    ("105560", "KB금융", "KOSPI"),
    ("055550", "신한지주", "KOSPI"),
    ("086790", "하나금융지주", "KOSPI"),
    ("316140", "우리금융지주", "KOSPI"),
    ("138040", "메리츠금융지주", "KOSPI"),
    ("024110", "기업은행", "KOSPI"),
    ("323410", "카카오뱅크", "KOSPI"),
    ("377300", "카카오페이", "KOSPI"),
    ("012330", "현대모비스", "KOSPI"),
    ("028260", "삼성물산", "KOSPI"),
    ("066570", "LG전자", "KOSPI"),
    ("003670", "포스코퓨처엠", "KOSPI"),
    ("015760", "한국전력", "KOSPI"),
    ("017670", "SK텔레콤", "KOSPI"),
    ("030200", "KT", "KOSPI"),
    ("032830", "삼성생명", "KOSPI"),
    ("096770", "SK이노베이션", "KOSPI"),
    ("034730", "SK", "KOSPI"),
    ("009150", "삼성전기", "KOSPI"),
    ("011200", "HMM", "KOSPI"),
    ("010130", "고려아연", "KOSPI"),
    ("009830", "한화솔루션", "KOSPI"),
    ("018260", "삼성에스디에스", "KOSPI"),
    ("010950", "S-Oil", "KOSPI"),
    ("033780", "KT&G", "KOSPI"),
    ("090430", "아모레퍼시픽", "KOSPI"),
    ("051900", "LG생활건강", "KOSPI"),
    ("259960", "크래프톤", "KOSPI"),
    ("036570", "NC", "KOSPI"),
    ("251270", "넷마블", "KOSPI"),
    ("003550", "LG", "KOSPI"),
    ("034020", "두산에너빌리티", "KOSPI"),
    ("042660", "한화오션", "KOSPI"),
    ("009540", "HD한국조선해양", "KOSPI"),
    ("329180", "HD현대중공업", "KOSPI"),
    ("267260", "HD현대일렉트릭", "KOSPI"),
    ("064350", "현대로템", "KOSPI"),
    ("047810", "한국항공우주", "KOSPI"),
    ("012450", "한화에어로스페이스", "KOSPI"),
    ("079550", "LIG디펜스앤에어로스페이스", "KOSPI"),
    ("352820", "하이브", "KOSPI"),
    ("000810", "삼성화재", "KOSPI"),
    ("071050", "한국금융지주", "KOSPI"),
    ("016360", "삼성증권", "KOSPI"),
    ("006800", "미래에셋증권", "KOSPI"),
    ("078930", "GS", "KOSPI"),
    ("011170", "롯데케미칼", "KOSPI"),
    ("097950", "CJ제일제당", "KOSPI"),
    ("271560", "오리온", "KOSPI"),
    ("282330", "BGF리테일", "KOSPI"),
    ("139480", "이마트", "KOSPI"),
    ("004020", "현대제철", "KOSPI"),
    ("010140", "삼성중공업", "KOSPI"),
    ("241560", "두산밥캣", "KOSPI"),
    ("267250", "HD현대", "KOSPI"),
    ("000720", "현대건설", "KOSPI"),
    ("028050", "삼성E&A", "KOSPI"),
    ("302440", "SK바이오사이언스", "KOSPI"),
    ("128940", "한미약품", "KOSPI"),
    ("000100", "유한양행", "KOSPI"),
    ("326030", "SK바이오팜", "KOSPI"),
    ("003490", "대한항공", "KOSPI"),
    ("180640", "한진칼", "KOSPI"),
    # KOSDAQ
    ("247540", "에코프로비엠", "KOSDAQ"),
    ("086520", "에코프로", "KOSDAQ"),
    ("091990", "셀트리온헬스케어", "KOSDAQ"),
    ("196170", "알테오젠", "KOSDAQ"),
    ("328130", "루닛", "KOSDAQ"),
    ("058470", "리노공업", "KOSDAQ"),
    ("066970", "엘앤에프", "KOSDAQ"),
    ("357780", "솔브레인", "KOSDAQ"),
    ("000990", "DB하이텍", "KOSPI"),
    ("042700", "한미반도체", "KOSPI"),
    ("240810", "원익IPS", "KOSDAQ"),
    ("095340", "ISC", "KOSDAQ"),
    ("277810", "레인보우로보틱스", "KOSDAQ"),
    ("056190", "에스에프에이", "KOSDAQ"),
    ("112040", "위메이드", "KOSDAQ"),
    ("293490", "카카오게임즈", "KOSDAQ"),
    ("263750", "펄어비스", "KOSDAQ"),
    ("035900", "JYP Ent.", "KOSDAQ"),
    ("041510", "에스엠", "KOSDAQ"),
    ("122870", "와이지엔터테인먼트", "KOSDAQ"),
    ("068760", "셀트리온제약", "KOSDAQ"),
    ("145020", "휴젤", "KOSDAQ"),
    ("214150", "클래시스", "KOSDAQ"),
    ("028300", "HLB", "KOSDAQ"),
    ("253450", "스튜디오드래곤", "KOSDAQ"),
    ("078340", "컴투스", "KOSDAQ"),
    ("194480", "데브시스터즈", "KOSDAQ"),
    ("067310", "하나마이크론", "KOSDAQ"),
    ("403870", "HPSP", "KOSDAQ"),
    ("140860", "파크시스템스", "KOSDAQ"),
    ("131970", "두산테스나", "KOSDAQ"),
    ("348370", "엔켐", "KOSDAQ"),
    ("450080", "에코프로머티", "KOSPI"),
]

# 이름→코드, 코드→이름 (중복 코드는 마지막 정의 기준)
_BY_NAME: dict[str, str] = {name: code for code, name, _ in TICKERS}
_BY_CODE: dict[str, str] = {code: name for code, name, _ in TICKERS}


def search(query: str, limit: int = 8) -> list[dict]:
    """이름/코드 부분일치 검색 — 자동완성용. 접두 일치를 우선 정렬."""
    q = (query or "").strip().lower()
    if not q:
        return []
    scored: list[tuple[int, dict]] = []
    for code, name, market in TICKERS:
        nl = name.lower()
        if q in nl or q in code:
            # 접두 일치(0) > 부분 일치(1)
            rank = 0 if (nl.startswith(q) or code.startswith(q)) else 1
            scored.append((rank, {"code": code, "name": name, "market": market}))
    scored.sort(key=lambda x: (x[0], x[1]["name"]))
    return [item for _, item in scored[:limit]]


def resolve(name_or_code: str) -> str | None:
    """이름 또는 6자리 코드를 종목코드로 변환. 못 찾으면 None.

    - 6자리 숫자: 코드로 간주(디렉터리에 없어도 그대로 통과 — pykrx 폴백 대상).
    - 이름: 정확 일치 우선, 없으면 유일한 부분일치 1건이면 그것으로.
    """
    s = (name_or_code or "").strip()
    if not s:
        return None
    if s.isdigit() and len(s) == 6:
        return s
    if s in _BY_NAME:
        return _BY_NAME[s]
    matches = search(s, limit=2)
    if len(matches) == 1:
        return matches[0]["code"]
    return None


def name_of(code: str) -> str | None:
    return _BY_CODE.get(code)
