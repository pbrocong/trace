# NCP 배포 가이드

## 1. VPC & 2-Tier Subnet
- VPC 생성 (10.0.0.0/16)
- **Public Subnet** 생성 (10.0.1.0/24) → Internet Gateway 연결 (외부 통신 가능)
- **Private Subnet** 생성 (10.0.2.0/24) → Internet Gateway 미연결 (외부 차단)
- Route Table:
  - Public: 0.0.0.0/0 → Internet Gateway
  - Private: 로컬(VPC 내부) 라우트만 — 외부 라우트 없음

## 2. Cloud DB for PostgreSQL  (Public Subnet 배치 + ACG 잠금)
- 2vCPU/2GB 인스턴스를 **Public Subnet (10.0.1.0/24)** 에 생성
- DB명 trace_cloud, 사용자 trace 생성 (**강한 비밀번호**)
- **ACG: 5432 인바운드를 앱 서버 ACG(또는 앱 서버 사설 IP)에서만 허용 — `0.0.0.0/0` 금지**
- **SSL 접속 강제**(sslmode=require), 비밀번호는 서버 `.env`에만 보관
- ⚠️ 퍼블릭 서브넷 배치라 **네트워크 격리는 없다.** 보안은 전적으로
  ACG 잠금·SSL·강한 자격증명에 의존하므로 위 3가지를 반드시 적용한다.
- (참고) §1의 Private Subnet은 이 구성에서 DB에 미사용 — 향후 격리 강화 시 DB를
  Private로 옮기면 됨.

## 3. Server (애플리케이션)  (Public Subnet 배치)
- Standard 2vCPU/4GB, Ubuntu 22.04, **Public Subnet (10.0.1.0/24)**
- Public IP 할당
- ACG: Load Balancer에서만 8000 인바운드 허용
- Cloud DB(Public Subnet)로 아웃바운드 5432 허용
- 배포:
  git clone <repo> && cd project
  pip install -e .
  playwright install chromium
  export $(cat .env | xargs)
  uvicorn traceapp.main:app --host 0.0.0.0 --port 8000

## 4. Load Balancer  (Public Subnet)
- Application LB 생성, 대상: Server:8000, 헬스체크 /health

## 5. Object Storage
- 버킷 trace-reports 생성
- HTML/PDF 업로드용 ACCESS/SECRET 키 발급

## 6. CLOVA Studio
- HyperCLOVA X API Key, Gateway, Request ID 발급
- .env에 주입

## 네트워크 요약
| 자원 | Subnet | 외부 접근 |
|------|--------|----------|
| Load Balancer | Public (10.0.1.0/24) | O (공인 IP) |
| NCP Server | Public (10.0.1.0/24) | O (LB 경유) |
| Object Storage | (NCP 관리형) | O (키 인증) |
| Cloud DB | Public (10.0.1.0/24) | △ ACG로 앱 서버만 허용 (`0.0.0.0/0` 금지) + SSL |
