# 설계: "내 편향 패턴" 집계 카드 (누적 대시보드)

- **작성일**: 2026-06-06
- **상태**: 승인됨 (구현 대기)
- **범위**: bundle A — 누적 대시보드에 편향 유형별 빈도 집계 추가 (단일 기능)
- **관련 문서**: `DESIGN_BRIEF.md`, `DESIGN_QA.md`, `DESIGN_HANDOFF.md`

## 1. 목적

누적 감사 대시보드(`/reports/dashboard`)에 전체 매매에서 감지된 **편향 유형별 빈도**를
순위 막대 리스트로 보여준다. 사용자가 "내 반복되는 약점"(예: FOMO가 가장 잦음)을
한눈에 인지하도록 돕는다.

현재 대시보드는 매매별 편향 태그와 고위험 건수만 보여주고, **유형별 누적 빈도 집계는 없다.**
이 갭 하나만 채운다.

## 2. 배경 (현재 구현 상태)

이미 구현된 것 (변경하지 않음):
- `GET /reports/dashboard` — 전체 평가 수익률 히어로 + 통계 3종(감사 건수/평균 편향점수/고위험) + 매매별 카드 + 빈 상태
- `GET /reports/pdf` — 동일 템플릿으로 PDF 생성
- `POST /reports/reset` — 초기화
- `_collect_audits()` — 각 감사를 dict로 수집 (`bias_types: list[str]` 포함)
- `_aggregate()` — 합계/평균/고위험/누적수익률 집계

따라서 본 작업은 `_aggregate()`에 집계 항목 1개 추가 + 템플릿 섹션 1개 추가 + 테스트다.

## 3. 데이터 흐름

```
_collect_audits(db, market)        # audits[].bias_types: list[str]  (기존)
    │
    ▼
_aggregate(audits)                 # stats["bias_pattern"] 추가  (변경)
    │
    ▼
render_audit_report(audits, period, stats)
    │
    ▼
audit_report.html.j2               # stats.bias_pattern 렌더  (변경)
```

## 4. 컴포넌트별 설계

### 4.1 `routers/reports.py` — `_aggregate()`에 `bias_pattern` 추가

- 모든 감사의 `bias_types` 문자열을 카운트한다.
- 출력: `bias_pattern: list[dict]`, 각 항목 `{"type": str, "count": int, "ratio": float}`
  - `ratio = count / max_count` (막대 너비용, 최상위 항목이 1.0 = 100%)
  - 정렬: `count` 내림차순, 동점 시 `type` 가나다(유니코드)순 — **결정적 출력**(테스트 안정성)
- 편향 유형이 하나도 없으면 `bias_pattern = []`.

스케치:
```python
from collections import Counter

def _aggregate(audits: list[dict]) -> dict:
    ...  # 기존 집계 유지
    counter: Counter[str] = Counter()
    for a in audits:
        counter.update(a.get("bias_types") or [])
    max_count = max(counter.values(), default=0)
    bias_pattern = [
        {"type": t, "count": c, "ratio": (c / max_count) if max_count else 0.0}
        for t, c in sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))
    ]
    return { ...기존..., "bias_pattern": bias_pattern }
```

`render_audit_report()`의 `stats=None` 폴백 dict에도 `"bias_pattern": []`를 추가해
키 부재로 인한 템플릿 오류를 막는다.

### 4.2 `audit_report.html.j2` — "내 편향 패턴" 카드

- 위치: 통계 카드(`.stats`) **아래**, 매매별 카드 루프 **위**.
- 노출 조건: `{% if stats.bias_pattern %}` (빈 리스트면 카드 자체를 렌더하지 않음).
- 각 행: 유형명 + 막대 + `N회`.

스케치:
```html
{% if stats.bias_pattern %}
<div class="card">
  <h2 class="cap">내 편향 패턴</h2>
  <div class="bp">
    {% for p in stats.bias_pattern %}
    <div class="bp-row">
      <span class="bp-name">{{ p.type }}</span>
      <span class="bp-bar"><i style="width: {{ (p.ratio * 100)|round(0, 'floor') }}%"></i></span>
      <span class="bp-cnt">{{ p.count }}회</span>
    </div>
    {% endfor %}
  </div>
</div>
{% endif %}
```

### 4.3 CSS (기존 토큰 재사용, 새 라이브러리 없음)

- `.bp-row`: grid `auto 1fr auto` (유형명 / 막대 / 횟수), 행 간격 10px.
- `.bp-bar`: 트랙 배경 `--fill`, radius pill; 내부 `i`는 `--blue` 채움, `min-width` 보장(1회도 보이게).
- `.bp-name` `--t2`, `.bp-cnt` `--t1` bold.

## 5. 엣지 케이스

| 상황 | 처리 |
|------|------|
| 감사 0건 | 기존 `{% if audits %}` 빈 상태가 처리 (이 카드 도달 안 함) |
| 감사 있으나 편향 유형 전무 | `bias_pattern == []` → 카드 숨김 |
| 1회짜리 유형 | `ratio` 작아도 `min-width`로 막대 보이게 |
| 동점 빈도 | `type` 유니코드순 보조 정렬로 결정적 출력 |

## 6. 테스트

`tests/test_reports_api.py`에 추가:
1. **집계 단위 테스트** — `bias_types`가 섞인 감사 dict 목록으로 `_aggregate()` 호출,
   `bias_pattern`의 카운트 값과 내림차순+동점 가나다 정렬을 검증.
2. **렌더 테스트** — 대시보드 HTML에 "내 편향 패턴" 문자열과 상위 유형이 포함되는지,
   편향이 전무한 경우 카드가 렌더되지 않는지 확인.

## 7. 범위 밖 (YAGNI)

- 감정 태그(`emotion_tag`) 집계 — `_collect_audits` dict에 없음, 별도 작업.
- 기간 필터 / 차트 라이브러리 / 단일-분석 PDF 엔드포인트.
- PDF 반영은 **자동** — 대시보드와 동일 템플릿을 쓰므로 패턴 카드가 PDF에도 포함됨.

## 8. 검증 기준 (완료 정의)

- `PYTHONIOENCODING=utf-8 python -m pytest -q` 전체 통과 (신규 테스트 포함).
- `ruff check src/traceapp/` 통과.
- 감사 데이터가 있는 대시보드에서 "내 편향 패턴" 카드가 순위 막대로 렌더됨(시각 확인).
- 편향이 전무한 경우 카드 미노출.
