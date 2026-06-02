from pathlib import Path
from jinja2 import Environment, FileSystemLoader, select_autoescape

_TEMPLATES = Path(__file__).parent / "templates"
_env = Environment(loader=FileSystemLoader(str(_TEMPLATES)),
                   autoescape=select_autoescape(["html", "j2"]))

TEST_CASES = [
    {"id": "TC-001", "agent": "Bias Detector",
     "input": "다들 오른다고 해서 급하게 매수",
     "expected": 'bias_types: ["FOMO"], confidence >= 0.8'},
    {"id": "TC-002", "agent": "Devil's Advocate",
     "input": "실적 발표 전 선매수, 확실한 호재",
     "expected": "counter_arguments 1개 이상, weakness_score > 0.0"},
    {"id": "TC-003", "agent": "Market Contextor",
     "input": "52주 고점 대비 95% 가격에서 매수",
     "expected": 'market_alignment: "AGAINST"'},
    {"id": "TC-004", "agent": "Synthesizer",
     "input": "Agent1=[], Agent2.weakness=0.8",
     "expected": "충돌 플래그 True, 두 관점 모두 리포트 기재"},
    {"id": "TC-005", "agent": "전체 파이프라인",
     "input": "정상 매매 일지 입력",
     "expected": 'bias_score <= 2.0, risk_tag "LOGICAL"'},
]

REPRO_STEPS = [
    "NCP Server Start",
    "환경변수 주입 (API Keys, DB Connection)",
    "로컬 FastAPI 실행 (uvicorn traceapp.main:app)",
    "테스트 데이터 주입 (샘플 매매 일지 5건)",
    "POST /audit/{trade_id} 로 OMC 에이전트 실행 확인",
    "GET /reports 로 HTML/PDF 생성 확인",
    "NCP Server Stop",
]

def build_test_manual(env_info: dict) -> str:
    template = _env.get_template("test_manual.html.j2")
    return template.render(cases=TEST_CASES, repro=REPRO_STEPS, env=env_info)
