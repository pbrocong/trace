# 내 편향 패턴 집계 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 누적 대시보드에 편향 유형별 빈도를 순위 막대 리스트("내 편향 패턴")로 추가한다.

**Architecture:** 순수 집계 함수 `_aggregate()`에 `bias_pattern` 항목 1개를 추가하고(`Counter`로 `bias_types` 카운트, max 정규화 ratio + 결정적 정렬), 동일 데이터를 쓰는 Jinja 템플릿 `audit_report.html.j2`에 조건부 카드 섹션을 추가한다. PDF는 같은 템플릿이라 자동 반영.

**Tech Stack:** Python 3.13 · FastAPI · Jinja2 · pytest (respx 불필요 — 집계는 순수 함수, 렌더는 인메모리 SQLite 픽스처)

> **커밋 주의:** 현재 브랜치는 `main`(기본 브랜치)다. 각 Task의 커밋 스텝은 사용자가 커밋을 승인할 때만 실행한다. 승인 시에는 먼저 작업 브랜치를 만든 뒤 커밋한다.

---

## File Structure

| 파일 | 역할 | 변경 |
|------|------|------|
| `src/traceapp/routers/reports.py` | `_aggregate()`에 `bias_pattern` 집계 추가 | 수정 |
| `src/traceapp/reporting/html_renderer.py` | `stats=None` 폴백 dict에 `bias_pattern: []` 추가 | 수정 |
| `src/traceapp/reporting/templates/audit_report.html.j2` | "내 편향 패턴" 카드 + CSS | 수정 |
| `tests/test_reports_api.py` | 집계 단위 테스트 + 렌더 테스트 | 수정 |

---

## Task 1: `_aggregate()`에 편향 패턴 집계 추가

**Files:**
- Modify: `src/traceapp/routers/reports.py` (`_aggregate`, 64-79행 부근 + 상단 import)
- Modify: `src/traceapp/reporting/html_renderer.py` (12-20행 폴백 dict)
- Test: `tests/test_reports_api.py`

- [ ] **Step 1: 실패하는 단위 테스트 작성**

`tests/test_reports_api.py` 최상단 import 블록에 추가:
```python
from traceapp.routers.reports import _aggregate
```

파일 끝에 테스트 2개 추가:
```python
def _audit(bias_types, score=5.0):
    # _aggregate가 참조하는 키만 채운 최소 dict (시세 없음 → cost/valuation 스킵)
    return {"bias_types": bias_types, "bias_score": score,
            "entry_price": 0.0, "quantity": 0, "current_price": None,
            "risk_tag": "MODERATE"}


def test_aggregate_bias_pattern_counts_and_order():
    audits = [
        _audit(["FOMO", "추격매수"]),
        _audit(["FOMO"]),
        _audit(["확증 편향", "FOMO"]),
    ]
    pattern = _aggregate(audits)["bias_pattern"]
    counts = {p["type"]: p["count"] for p in pattern}
    assert counts == {"FOMO": 3, "추격매수": 1, "확증 편향": 1}
    # 최다 빈도가 맨 앞, ratio는 max 기준 정규화(FOMO 3 → 1.0)
    assert pattern[0]["type"] == "FOMO"
    assert pattern[0]["count"] == 3 and pattern[0]["ratio"] == 1.0
    # 동점(count=1)은 type 유니코드 오름차순 → 결정적
    tied = [p["type"] for p in pattern if p["count"] == 1]
    assert tied == sorted(tied)


def test_aggregate_bias_pattern_empty_when_no_bias():
    assert _aggregate([_audit([])])["bias_pattern"] == []
    assert _aggregate([])["bias_pattern"] == []
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `PYTHONIOENCODING=utf-8 python -m pytest tests/test_reports_api.py::test_aggregate_bias_pattern_counts_and_order -v`
Expected: FAIL — `KeyError: 'bias_pattern'`

- [ ] **Step 3: 최소 구현**

`src/traceapp/routers/reports.py` 상단 import에 추가:
```python
from collections import Counter
```

`_aggregate()`의 `return {` 직전에 집계 로직 추가하고 반환 dict에 `bias_pattern` 키 추가:
```python
def _aggregate(audits: list[dict]) -> dict:
    total = len(audits)
    avg_score = round(sum(a["bias_score"] for a in audits) / total, 1) if total else 0
    cost = sum(a["entry_price"] * a["quantity"] for a in audits if a["current_price"])
    valuation = sum(a["current_price"] * a["quantity"] for a in audits if a["current_price"])
    total_return = round((valuation - cost) / cost * 100, 2) if cost else None

    counter: Counter[str] = Counter()
    for a in audits:
        counter.update(a.get("bias_types") or [])
    max_count = max(counter.values(), default=0)
    bias_pattern = [
        {"type": t, "count": c, "ratio": (c / max_count) if max_count else 0.0}
        for t, c in sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))
    ]

    return {
        "total": total,
        "avg_score": avg_score,
        "high_risk": sum(1 for a in audits if a["risk_tag"] == "HIGH_RISK"),
        "priced": sum(1 for a in audits if a["current_price"]),
        "total_return_pct": total_return,
        "total_pl": round(valuation - cost) if cost else None,
        "valuation": round(valuation) if cost else None,
        "cost": round(cost) if cost else None,
        "bias_pattern": bias_pattern,
    }
```

`src/traceapp/reporting/html_renderer.py`의 `stats=None` 폴백 dict에 키 추가(템플릿 KeyError 방지):
```python
        stats = {
            "total": len(audits),
            "avg_score": avg,
            "high_risk": sum(1 for a in audits if a.get("risk_tag") == "HIGH_RISK"),
            "total_return_pct": None, "total_pl": None,
            "valuation": None, "cost": None, "priced": 0,
            "bias_pattern": [],
        }
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `PYTHONIOENCODING=utf-8 python -m pytest tests/test_reports_api.py -v`
Expected: 신규 2개 포함 전부 PASS

- [ ] **Step 5: (승인 시) 커밋**

```bash
git add tests/test_reports_api.py src/traceapp/routers/reports.py src/traceapp/reporting/html_renderer.py
git commit -m "feat: aggregate bias-type frequency for dashboard"
```

---

## Task 2: "내 편향 패턴" 카드 템플릿 + CSS

**Files:**
- Modify: `src/traceapp/reporting/templates/audit_report.html.j2` (CSS는 `</style>` 직전, 카드는 `.stats` 카드 닫힘 후 `{% for a in audits %}` 직전)
- Test: `tests/test_reports_api.py`

- [ ] **Step 1: 실패하는 렌더 테스트 작성**

`tests/test_reports_api.py` 파일 끝에 추가 (기존 `_client()` 픽스처는 `bias_types=["FOMO"]` 감사 1건 보유):
```python
def test_dashboard_shows_bias_pattern_card():
    client, _ = _client()
    resp = client.get("/reports/dashboard")
    assert "내 편향 패턴" in resp.text
    assert "1회" in resp.text          # FOMO 1건 → "1회"
    assert "bp-bar" in resp.text       # 막대 요소 렌더 확인
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `PYTHONIOENCODING=utf-8 python -m pytest tests/test_reports_api.py::test_dashboard_shows_bias_pattern_card -v`
Expected: FAIL — `assert "내 편향 패턴" in resp.text` 에서 실패

- [ ] **Step 3: CSS 추가**

`src/traceapp/reporting/templates/audit_report.html.j2`의 `.empty { ... }` 규칙 다음, `</style>` 직전에 추가:
```css
  .cap { font-size:13px; font-weight:700; color:var(--t3); margin-bottom:14px; letter-spacing:0.02em; }
  .bp-row { display:grid; grid-template-columns:96px 1fr 40px; align-items:center; gap:10px; margin-bottom:10px; }
  .bp-row:last-child { margin-bottom:0; }
  .bp-name { font-size:13px; font-weight:700; color:var(--t2); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .bp-bar { height:10px; background:var(--fill); border-radius:999px; overflow:hidden; }
  .bp-bar i { display:block; height:100%; background:var(--blue); border-radius:999px; min-width:6px; }
  .bp-cnt { font-size:13px; font-weight:800; color:var(--t1); text-align:right; }
```

- [ ] **Step 4: 카드 HTML 추가**

`.stats` 카드의 닫는 `</div>`(통계 카드 끝) 다음 줄, `{% for a in audits %}` 바로 앞에 추가:
```html
  {% if stats.bias_pattern %}
  <div class="card">
    <div class="cap">내 편향 패턴</div>
    {% for p in stats.bias_pattern %}
    <div class="bp-row">
      <span class="bp-name">{{ p.type }}</span>
      <span class="bp-bar"><i style="width: {{ (p.ratio * 100)|round(0, 'floor')|int }}%"></i></span>
      <span class="bp-cnt">{{ p.count }}회</span>
    </div>
    {% endfor %}
  </div>
  {% endif %}
```

- [ ] **Step 5: 테스트 통과 확인**

Run: `PYTHONIOENCODING=utf-8 python -m pytest tests/test_reports_api.py -v`
Expected: 전부 PASS (기존 `test_reset_clears_reports`의 빈 상태도 그대로 통과 — 감사 0건이면 `{% if audits %}`가 false라 카드 미렌더)

- [ ] **Step 6: 린트 확인**

Run: `PYTHONIOENCODING=utf-8 python -m ruff check --output-format=concise src/traceapp/`
Expected: All checks passed!

- [ ] **Step 7: (승인 시) 커밋**

```bash
git add src/traceapp/reporting/templates/audit_report.html.j2 tests/test_reports_api.py
git commit -m "feat: render '내 편향 패턴' ranked-bar card on dashboard"
```

---

## Task 3: 시각 확인 (수동)

**Files:** 없음 (검증만)

- [ ] **Step 1: 데이터 있는 대시보드 렌더 확인**

`local.db`에 감사 데이터가 있는 상태에서 서버를 띄우고(`scripts/`의 라이브 하네스 또는 uvicorn) `/reports/dashboard`를 열어 "내 편향 패턴" 카드가 순위 막대로 보이는지 확인.
편향 유형이 여러 개면 최다 항목 막대가 100%로 가장 길고 내림차순 정렬되는지 확인.

- [ ] **Step 2: 빈/무편향 케이스 확인**

감사가 없거나 모든 감사의 `bias_types`가 비면 카드가 노출되지 않는지 확인.

---

## Self-Review

**Spec coverage:**
- Spec §4.1 (`_aggregate` bias_pattern) → Task 1 ✓
- Spec §4.2 (템플릿 카드) → Task 2 Step 4 ✓
- Spec §4.3 (CSS) → Task 2 Step 3 ✓
- Spec §5 (엣지: 0건/무편향/1회 min-width/동점 정렬) → Task 1(정렬·empty) + Task 2(min-width) + Task 3 ✓
- Spec §6 (집계+렌더 테스트) → Task 1 Step 1, Task 2 Step 1 ✓
- Spec §7 (PDF 자동 반영) → 동일 템플릿이므로 별도 작업 없음, Task 2에서 충족 ✓
- Spec §8 (pytest/ruff/시각) → Task 1 Step 4, Task 2 Step 6, Task 3 ✓

**Placeholder scan:** 모든 코드 스텝에 실제 코드 포함, TODO/TBD 없음 ✓

**Type consistency:** `bias_pattern` 항목 키 `type`/`count`/`ratio`가 Task 1(생성)·Task 2(`p.type`/`p.count`/`p.ratio` 렌더)·테스트에서 일관됨 ✓
