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
- NAVER 뉴스 → CLOVA Summary/Sentiment 체인은 클라이언트(`naver_news.py`)까지 구현되어 있으나,
  현재 감사 MVP의 라이브 경로에는 미연결(deferred). Agent 3(Market Contextor)는 pykrx 시세
  데이터로 동작한다. 뉴스 센티먼트 연동은 후속 확장 항목.
