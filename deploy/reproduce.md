# 재현 절차

## 로컬 빠른 재현 (데모용)
1. `pip install -e ".[dev]" && playwright install chromium`
2. `cp .env.example .env` 후 CLOVA/NAVER 키 입력 (pykrx는 키 불필요)
3. 로컬 PostgreSQL 기동 후 `python scripts/seed.py`
4. `uvicorn traceapp.main:app --reload`
5. 감사 실행: `for i in 1 2 3 4 5; do curl -X POST localhost:8000/audit/$i; done`
6. 대시보드 확인: 브라우저로 `localhost:8000/reports/dashboard`
7. 테스트 매뉴얼/PDF 생성 확인

## Windows 주의
- pykrx 라이브 호출 시 `PYTHONIOENCODING=utf-8` 환경변수 필요 (한글 출력 인코딩)
- PDF 생성(Playwright)은 `greenlet==3.1.1` 필요. greenlet 3.5.x는 Python 3.13/Windows에서
  `ImportError: DLL load failed _greenlet`로 실패하므로 pyproject에 핀 고정됨.
  증상 발생 시 `pip install --force-reinstall "greenlet==3.1.1"`.

## NCP 전체 재현 (평가용)
1. deploy/ncp-setup.md 따라 인프라 구성 (2-Tier: Public LB·Server / Private Cloud DB)
2. Server에 배포 후 위 5~7단계 반복
3. 시연 종료 후 Server Stop (비용 종료)

## 전체 테스트 실행
`pytest -v`  → 전체 PASS 확인

## 범위 메모 (Scope)
- NAVER 뉴스 → CLOVA 요약+감성 체인이 `NewsAnalyzer`(`agents/news_analyzer.py`)로 라이브
  경로에 연결됨. 감사 실행 시 종목명으로 뉴스를 수집해 요약+감성을 단일 CLOVA 호출로 산출하고,
  Agent 3(Market Contextor)가 pykrx 시세와 함께 참조한다. NAVER/CLOVA 키 미설정 시 뉴스 단계는
  자동으로 생략(graceful)되며, 호출 실패 시에도 시세만으로 감사가 계속된다.
- 요약+감성은 스펙의 2단계(Summary→Sentiment) 대신 효율을 위해 단일 호출로 통합했다.
- 익명화: 뉴스 경유로 실제 종목명이 결과 텍스트에 섞일 수 있어, 영속화 직전
  `redact_result()`가 종목명·티커를 `[종목]`으로 치환해 `bias_audits`(클라우드 업로드 대상)와
  `trade_hash` 익명화의 일관성을 유지한다. 뉴스 본문에 남는 간접 신호(주가 수치 등)는 범위 외.
