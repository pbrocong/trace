# SERVER_RUNBOOK — TRACE 배포 운영서

> 개발은 **Windows**, 배포는 **NCP 리눅스(Ubuntu)**. 이 문서는 실제 반영 전에 보는
> 단일 기준 문서다. 인프라 구성(2-Tier VPC)은 `deploy/ncp-setup.md`, 재현 절차는
> `deploy/reproduce.md` 참조.
>
> ⚠️ **이 문서·리포지토리에 비밀값(키·비밀번호·서버주소)을 직접 쓰지 않는다.**
> 모든 비밀값은 서버의 `.env`(권한 600)에만 둔다. 자리표시자는 `<...>`로 표기.
>
> ⚠️ Claude는 NCP 콘솔·크레덴셜·SSH 접근이 없다. 아래 명령은 **사용자가 직접**
> 콘솔/SSH에서 실행한다. 서버에서 명령 실행 전, 무엇을 왜 하는지 이 문서로 확인한다.

---

## 1. 토폴로지 & 실행 위치

| 자원 | 위치 | 외부 접근 | 포트 |
|------|------|-----------|------|
| Load Balancer | Public Subnet (10.0.1.0/24) | O (공인 IP) | 80/443 → 8000 |
| **앱 서버 (이 런북 대상)** | Public Subnet, Ubuntu 22.04 | LB 경유만 | **8000** |
| Cloud DB (PostgreSQL) | **Public Subnet (10.0.1.0/24)** | ACG로 앱 서버만 (5432) | 5432 |
| Object Storage | NCP 관리형 | 키 인증 | - |

> 🔒 **DB는 퍼블릭 서브넷 배치(사용자 선택)라 네트워크 격리가 없다.** 보안은 ACG·SSL·자격증명에 의존:
> ① ACG 5432 인바운드를 **앱 서버 ACG/사설 IP만** 허용(`0.0.0.0/0` 금지) ② **SSL 강제**(`sslmode=require`) ③ 강한 DB 비밀번호. 셋 다 필수.

- 앱 실행 위치: 앱 서버의 `/opt/trace`(베어메탈) 또는 컨테이너 `/app`(Docker).
- 리스닝: `0.0.0.0:8000`. 외부 노출은 LB가 담당, 헬스체크 경로 `/health`.

## 2. 환경변수 (`.env` — 서버에만, 커밋 금지)

`.env.example`를 복사해 채운다. `cp .env.example .env && chmod 600 .env`

| 변수 | 용도 | 비고 |
|------|------|------|
| `DATABASE_URL` | 운영 DB 접속 | 프로덕션은 **Cloud DB**(퍼블릭 서브넷) + **SSL 강제**: `postgresql://trace:<PW>@<NCP_CLOUD_DB_HOST>:5432/trace_cloud?sslmode=require` |
| `CLOUD_DATABASE_URL` | (선택) 분리 사용 시 | 미사용 시 비움 |
| `CLOVA_API_KEY` / `CLOVA_API_GATEWAY` / `CLOVA_REQUEST_ID` | HyperCLOVA X | 미설정 시 분석 실패(graceful) |
| `NAVER_CLIENT_ID` / `NAVER_CLIENT_SECRET` | 뉴스 | 미설정 시 뉴스 단계 자동 생략(graceful) |
| `NCP_ACCESS_KEY` / `NCP_SECRET_KEY` | Object Storage | 리포트 업로드 연결 시 |
| `NCP_BUCKET` / `NCP_ENDPOINT` | Object Storage | 기본값 있음 |

> pykrx(시세)는 키 불필요. 시세/뉴스/CLOVA 실패는 500 대신 부분 결과로 진행(graceful degradation).

## 3. 배포 전 점검표 (Windows 로컬에서 먼저)

- [ ] `set PYTHONIOENCODING=utf-8 && python -m pytest -q` → 전체 PASS
- [ ] `python -m ruff check src/traceapp/` → 통과
- [ ] **비밀값 노출 검사**: `git status`에 `.env` 없음 확인, diff에 키/비밀번호 문자열 없음
- [ ] 발표 데모 흐름 로컬 확인: 입력 → 분석 → 결과 → `/reports/dashboard`(편향 패턴 카드 포함)
- [ ] 배포 대상 커밋 SHA 기록(롤백 기준): `git rev-parse HEAD`

## 4. 실행 명령 — 방법 A: Docker (권장, 재현성)

서버(Ubuntu)에 Docker 설치 후, 코드 클론 + `.env` 작성 완료 상태에서:

```bash
# 4-A-1. 이미지 빌드 (Chromium+의존성 포함, 수 분 소요)
docker build -t trace:<SHA> .

# 4-A-2. 컨테이너 기동 (.env 주입, 8000 노출, 자동 재시작)
docker run -d --name trace --env-file .env -p 8000:8000 --restart unless-stopped trace:<SHA>

# 4-A-3. DB 스키마 최초 1회 생성 (앱은 자동 생성 안 함)
docker exec trace python -c "import traceapp.models; from traceapp.db import Base, engine; Base.metadata.create_all(engine)"
#  └ 발표용 샘플까지 넣으려면: docker exec trace python scripts/seed.py
```
- `<SHA>`는 §3에서 기록한 커밋 해시. 태그를 SHA로 두면 롤백이 명확해진다.
- `--env-file .env`로 비밀값을 주입하므로 이미지엔 비밀값이 없다(`.dockerignore`가 `.env` 제외).

## 5. 실행 명령 — 방법 B: 베어메탈 systemd (대안)

```bash
# 5-B-1. 코드/가상환경 (/opt/trace)
sudo mkdir -p /opt/trace && sudo chown $USER /opt/trace
git clone <REPO_URL> /opt/trace && cd /opt/trace
python3 -m venv .venv && . .venv/bin/activate
pip install -e . && playwright install --with-deps chromium

# 5-B-2. 비밀값
cp .env.example .env && chmod 600 .env   # 편집기로 키 입력

# 5-B-3. DB 스키마 최초 1회
python -c "import traceapp.models; from traceapp.db import Base, engine; Base.metadata.create_all(engine)"

# 5-B-4. 서비스 등록 (deploy/trace.service 사용)
sudo cp deploy/trace.service /etc/systemd/system/trace.service
sudo systemctl daemon-reload && sudo systemctl enable --now trace
```
> 리눅스에선 `PYTHONIOENCODING=utf-8`이 유닛 파일에 이미 들어있다(한글 인코딩 안전).

## 6. 배포 후 검증

```bash
curl -fsS http://127.0.0.1:8000/health        # 200 / {"status":"ok"} 확인
curl -fsS http://<LB_PUBLIC_IP>/health         # LB 경유 확인
```
- 브라우저로 입력 UI(`/`)·대시보드(`/reports/dashboard`) 데모 흐름 1회 점검.
- 분석 1건 실행해 결과 화면(수익률·편향 배지·에이전트 코멘트) 정상 확인.

## 7. 롤백

| 방법 | 명령 |
|------|------|
| **Docker** | `docker stop trace && docker rm trace` 후 직전 SHA로 재기동: `docker run -d --name trace --env-file .env -p 8000:8000 --restart unless-stopped trace:<PREV_SHA>` |
| **systemd** | `cd /opt/trace && git checkout <PREV_SHA> && pip install -e . && sudo systemctl restart trace` |
| **즉시 중단** | Docker: `docker stop trace` · systemd: `sudo systemctl stop trace` |

- DB 스키마는 본 변경에서 마이그레이션이 없으므로 롤백 시 스키마 조치 불필요.
- 이미지를 SHA 태그로 보관하면 직전 버전이 항상 남아 즉시 되돌릴 수 있다.

## 8. 비용 종료 (시연 후)

- 앱 서버: Docker `docker stop trace` 또는 NCP 콘솔에서 **Server Stop**.
- Cloud DB / LB: 시연 종료 시 콘솔에서 정지(과금 종료). 데이터 보존 필요 여부 먼저 확인.

## 9. Windows(개발) ↔ Linux(배포) 차이

| 항목 | Windows 로컬 | Linux 배포 |
|------|--------------|------------|
| 한글 인코딩 | `PYTHONIOENCODING=utf-8` **필수**(pykrx 크래시 방지) | 기본 UTF-8 로케일이라 불필요하나 이미지/유닛에 명시해 일관성 유지 |
| greenlet | `==3.1.1` 핀 필수(3.5.x DLL 로드 실패) | pyproject 핀 그대로 사용(리눅스도 호환, 변경 불필요) |
| Playwright | `playwright install chromium` | `playwright install --with-deps chromium`(OS 라이브러리까지) |
| DB | SQLite/로컬 PG로 데모 | Cloud DB(PostgreSQL, Private Subnet) |
| 실행 | `uvicorn ... --reload` | Docker/ systemd, `--reload` 미사용 |

## 10. 비밀값 취급 규칙 (요약)

- 키·비밀번호·서버주소·DB 접속문자열은 **`.env`에만**. 리포·이 문서·로그·캡처에 노출 금지.
- `.gitignore`가 `.env`·`*.db`·`*.pdf`·`*.png`를 제외함. `.dockerignore`가 `.env`를 이미지에서 제외함.
- 배포 전 점검표의 "비밀값 노출 검사" 항목을 반드시 수행.
