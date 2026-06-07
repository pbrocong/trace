/* global React, Icon, Button, Badge, Card, SectionTitle, Logo */

const DEMO_RESULT = {
  bias: { type: "추격매수 (FOMO)", score: 72, risk: "high", riskLabel: "위험 높음" },
  returnPct: 6.2,            // demo profit, side=buy → up (red)
  verdict: "이번 매매는 ‘추격매수’ 성향이 강하게 나타났어요. 지금은 수익 구간이지만, 결정의 근거보다 분위기가 앞섰던 점은 짚어볼 만합니다.",
  agents: [
    { key: "bias", icon: Icon.shield, label: "편향 감지",
      text: "급등을 본 뒤 ‘더 오를 것 같다’는 기대로 따라 들어간 추격매수 신호가 뚜렷해요. 이미 많이 오른 구간에서 매수가 이뤄졌고, 근거도 외부 소식 위주였습니다. 놓칠까 봐 서두르는 마음(FOMO)이 결정을 앞당겼을 가능성이 높아요." },
    { key: "devil", icon: Icon.gavel, label: "악마의 변호인",
      text: "만약 지금이 단기 고점이라면요? 같은 소식에 이미 많은 사람이 들어왔다면 추가 상승 여력은 생각보다 적을 수 있어요. 분할 매수나 손절 기준을 미리 정해두면 되돌림에 덜 휘둘립니다." },
    { key: "market", icon: Icon.globe, label: "시장 맥락",
      text: "최근 거래량이 평소보다 크게 늘었고, 관련 뉴스의 분위기는 대체로 긍정적이었어요. 다만 단기 변동성도 함께 커진 상태라, 짧은 흐름만 보고 판단하기엔 신호가 섞여 있습니다." },
  ],
  memo: "다음엔 매수 전에 ‘왜 지금인가’를 한 줄로 적어 보세요. 소식이 아니라 내 기준이 먼저면 추격매수를 크게 줄일 수 있어요.",
  sentiment: { label: "긍정 우세", tone: "up" },
  news: [
    "거래량 급증 속 변동성 확대… 단기 과열 신호도",
    "업종 전반 투자심리 개선, 그러나 ‘쏠림’ 경계론",
    "전문가 “뉴스 추종 매매, 분할 접근 권고”",
  ],
};

function ResultScreen({ form, partial, onRestart, onDashboard }) {
  const r = DEMO_RESULT;
  const t = form.ticker || { name: "가온전자", code: "데모 001", hue: "#fb923c", sector: "반도체" };
  const up = form.side !== "sell"; // demo: buy → profit shown red(up)
  const pColor = up ? "var(--trace-up)" : "var(--trace-down)";
  const pBg = up ? "var(--trace-up-soft)" : "var(--trace-down-soft)";
  const sideLabel = form.side === "sell" ? "매도" : "매수";

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100%" }}>
      {/* Header */}
      <header style={{ padding: "14px 16px", borderBottom: "1px solid var(--cal-hairline)",
        display: "flex", alignItems: "center", gap: 8, position: "sticky", top: 0, background: "#fff", zIndex: 5 }}>
        <button onClick={onRestart} style={{ width: 38, height: 38, borderRadius: 10, border: "1px solid var(--cal-hairline)",
          background: "#fff", color: "var(--cal-ink)", display: "inline-flex", alignItems: "center", justifyContent: "center", cursor: "pointer", flexShrink: 0 }}>
          <Icon.arrowLeft size={19} />
        </button>
        <div style={{ flex: 1 }}>
          <div style={{ fontSize: 16, fontWeight: 700, color: "var(--cal-ink)" }}>분석 결과</div>
        </div>
        <Badge tone="demo" style={{ fontSize: 11 }}>데모용 샘플 분석</Badge>
      </header>

      <div className="app-scroll" style={{ padding: "18px 18px 28px", display: "flex", flexDirection: "column", gap: 26 }}>

        {/* ───── 요약 ───── */}
        <section className="rise">
          <SectionTitle sub="한눈에 보는 핵심">요약</SectionTitle>

          {/* Return hero card */}
          <Card pad={20} style={{ background: pBg, border: "none" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 14 }}>
              <Logo t={t} size={36} />
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ fontSize: 15.5, fontWeight: 700, color: "var(--cal-ink)" }}>{t.name}</div>
                <div style={{ fontSize: 12.5, color: "var(--cal-muted)" }}>{t.sector} · {t.code}</div>
              </div>
              <Badge tone={form.side === "sell" ? "down" : "up"} style={{ background: "#fff" }}>{sideLabel}</Badge>
            </div>
            <div style={{ fontSize: 13, fontWeight: 600, color: pColor, opacity: 0.85 }}>실시간 수익률 · 데모 기준</div>
            <div className="num" style={{ display: "flex", alignItems: "baseline", gap: 6, marginTop: 2 }}>
              <span style={{ color: pColor }}><Icon.up size={30} style={{ display: up ? "block" : "none" }} /></span>
              <span style={{ fontSize: 46, fontWeight: 800, letterSpacing: "-0.02em", color: pColor, lineHeight: 1 }}>
                {up ? "+" : "−"}{r.returnPct}%
              </span>
            </div>
            <div style={{ fontSize: 12.5, color: "var(--cal-muted)", marginTop: 8 }}>
              상승=빨강 · 하락=파랑 (국내 시세 관례) · 실제 금액 아님
            </div>
          </Card>

          {/* Bias badges */}
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 8, marginTop: 12 }}>
            <StatCell label="편향 유형" value="추격매수" hint="FOMO" />
            <StatCell label="편향 점수" value={<span className="num">{r.bias.score}<span style={{ fontSize: 13, color: "var(--cal-muted)" }}> /100</span></span>} />
            <StatCell label="위험 등급" value={<Badge tone="high">높음</Badge>} />
          </div>

          {/* One-line verdict */}
          <Card pad={15} style={{ marginTop: 12, display: "flex", gap: 11, alignItems: "flex-start" }}>
            <span style={{ width: 30, height: 30, borderRadius: 8, background: "var(--cal-ink)", color: "#fff", flexShrink: 0,
              display: "inline-flex", alignItems: "center", justifyContent: "center", marginTop: 1 }}><Icon.scale size={17} /></span>
            <p style={{ margin: 0, fontSize: 14, lineHeight: 1.6, color: "var(--cal-body)" }}>{r.verdict}</p>
          </Card>
        </section>

        {partial && (
          <div style={{ display: "flex", gap: 9, padding: "11px 13px", background: "var(--risk-mid-bg)", borderRadius: "var(--radius-md)", color: "var(--risk-mid-fg)" }}>
            <Icon.info size={17} />
            <span style={{ fontSize: 13, fontWeight: 600 }}>일부 데이터만으로 분석한 결과예요. 뉴스 일부가 빠졌을 수 있어요.</span>
          </div>
        )}

        {/* ───── 근거 ───── */}
        <section className="rise">
          <SectionTitle sub="에이전트 3종이 본 이유">근거</SectionTitle>
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            {r.agents.map((a) => (
              <Card key={a.key} pad={15}>
                <div style={{ display: "flex", alignItems: "center", gap: 9, marginBottom: 9 }}>
                  <span style={{ width: 28, height: 28, borderRadius: 8, background: "var(--cal-surface-card)", color: "var(--cal-ink)",
                    display: "inline-flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}><a.icon size={16} /></span>
                  <span style={{ fontSize: 14.5, fontWeight: 700, color: "var(--cal-ink)", whiteSpace: "nowrap" }}>{a.label}</span>
                </div>
                <p style={{ margin: 0, fontSize: 13.5, lineHeight: 1.65, color: "var(--cal-body)" }}>{a.text}</p>
              </Card>
            ))}
          </div>

          {/* News */}
          <div style={{ marginTop: 14 }}>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 9 }}>
              <span style={{ fontSize: 13.5, fontWeight: 700, color: "var(--cal-ink)" }}>관련 뉴스</span>
              <Badge tone={r.sentiment.tone} dot>{r.sentiment.label}</Badge>
            </div>
            <Card pad={4}>
              {r.news.map((n, i) => (
                <a key={i} href="#" onClick={(e) => e.preventDefault()} style={{ display: "flex", alignItems: "center", gap: 10, padding: "12px 12px",
                  textDecoration: "none", borderTop: i ? "1px solid var(--cal-hairline-soft)" : "none" }}>
                  <span style={{ flex: 1, fontSize: 13.5, lineHeight: 1.45, color: "var(--cal-body)" }}>
                    {n} <span style={{ color: "var(--cal-muted-soft)", fontSize: 11.5 }}>· 데모 뉴스</span>
                  </span>
                  <span style={{ color: "var(--cal-muted-soft)" }}><Icon.ext size={15} /></span>
                </a>
              ))}
            </Card>
          </div>
        </section>

        {/* ───── 다음 행동 ───── */}
        <section className="rise">
          <SectionTitle sub="다음 매매를 위한 한 줄">다음 행동</SectionTitle>
          <Card pad={16} style={{ background: "var(--cal-surface-dark)", border: "none" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 7, marginBottom: 8 }}>
              <span style={{ color: "var(--cal-badge-emerald)" }}><Icon.check size={17} /></span>
              <span style={{ fontSize: 12.5, fontWeight: 700, letterSpacing: "0.03em", color: "var(--cal-on-dark-soft)", textTransform: "uppercase" }}>개선 메모</span>
            </div>
            <p style={{ margin: 0, fontSize: 15, lineHeight: 1.6, color: "#fff", fontWeight: 500 }}>{r.memo}</p>
          </Card>

          <div style={{ display: "flex", flexDirection: "column", gap: 10, marginTop: 14 }}>
            <Button fullWidth onClick={onRestart} iconLeft={<Icon.refresh size={18} />}>다른 매매 분석하기</Button>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10 }}>
              <Button variant="secondary" onClick={onDashboard} iconLeft={<Icon.chart size={17} />}>누적 리포트</Button>
              <Button variant="secondary" iconLeft={<Icon.doc size={17} />}>PDF 저장</Button>
            </div>
          </div>
        </section>

        <p style={{ textAlign: "center", fontSize: 11.5, lineHeight: 1.5, color: "var(--cal-muted-soft)", margin: "4px 8px 0" }}>
          모든 수치·뉴스·종목은 데모용 가상 예시입니다. 투자 판단의 근거가 아니며, 실제 투자 책임은 본인에게 있습니다.
        </p>
      </div>
    </div>
  );
}

function StatCell({ label, value, hint }) {
  return (
    <div style={{ background: "#fff", border: "1px solid var(--cal-hairline)", borderRadius: "var(--radius-md)", padding: "12px 12px", textAlign: "center" }}>
      <div style={{ fontSize: 11.5, fontWeight: 600, color: "var(--cal-muted)", marginBottom: 6 }}>{label}</div>
      <div style={{ fontSize: 17, fontWeight: 700, color: "var(--cal-ink)", display: "flex", alignItems: "center", justifyContent: "center", minHeight: 24 }}>{value}</div>
      {hint && <div style={{ fontSize: 11, color: "var(--cal-muted-soft)", marginTop: 3 }}>{hint}</div>}
    </div>
  );
}

Object.assign(window, { ResultScreen, DEMO_RESULT });
