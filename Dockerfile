# TRACE — 리눅스 배포 이미지
# 개발: Windows / 배포: NCP Ubuntu(컨테이너). Windows 전용 제약(greenlet 핀,
# PYTHONIOENCODING)은 이 이미지에서도 무해하게 유지해 동작 일관성을 맞춘다.
FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONIOENCODING=utf-8 \
    PIP_NO_CACHE_DIR=1 \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright

WORKDIR /app

# 1) 패키지 설치 — editable(-e)로 설치해 src 트리를 그대로 유지한다.
#    traceapp은 __file__ 기준으로 templates/prompts(.html/.txt/.j2)를 읽으므로,
#    일반 설치(파일 누락 위험) 대신 editable로 런타임 데이터 경로를 보장한다.
COPY pyproject.toml ./
COPY src ./src
RUN pip install --upgrade pip && pip install -e .

# 2) Playwright Chromium + OS 의존성 (PDF 렌더링용). slim 이미지엔 브라우저
#    런타임 라이브러리가 없으므로 --with-deps로 apt 의존성까지 함께 설치한다.
RUN playwright install --with-deps chromium

# 3) 운영 스크립트(스키마 초기화/시드 등)
COPY scripts ./scripts

EXPOSE 8000

# DB 스키마는 컨테이너 최초 1회 별도로 생성한다(SERVER_RUNBOOK.md 참조).
# 앱은 시작 시 테이블을 만들지 않는다.
CMD ["uvicorn", "traceapp.main:app", "--host", "0.0.0.0", "--port", "8000"]
