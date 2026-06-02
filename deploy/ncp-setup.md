# NCP 배포 가이드

## 1. VPC & 2-Tier Subnet
- VPC 생성 (10.0.0.0/16)
- **Public Subnet** 생성 (10.0.1.0/24) → Internet Gateway 연결 (외부 통신 가능)
- **Private Subnet** 생성 (10.0.2.0/24) → Internet Gateway 미연결 (외부 차단)
- Route Table:
  - Public: 0.0.0.0/0 → Internet Gateway
  - Private: 로컬(VPC 내부) 라우트만 — 외부 라우트 없음

## 2. Cloud DB for PostgreSQL  (Private Subnet 배치)
- 2vCPU/2GB 인스턴스를 **Private Subnet (10.0.2.0/24)** 에 생성
- DB명 trace_cloud, 사용자 trace 생성
- ACG: NCP Server(Public)에서만 5432 인바운드 허용
- 인터넷에서 직접 접근 불가 → DB 보안 격리 (2-Tier 핵심)

## 3. Server (애플리케이션)  (Public Subnet 배치)
- Standard 2vCPU/4GB, Ubuntu 22.04, **Public Subnet (10.0.1.0/24)**
- Public IP 할당
- ACG: Load Balancer에서만 8000 인바운드 허용
- Private Subnet의 Cloud DB로는 아웃바운드 5432 허용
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
| Cloud DB | **Private (10.0.2.0/24)** | **X (Server만)** |
