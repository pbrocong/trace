/* global React, Icon, Button, Badge, Card */
const { useState: useStateMisc, useEffect: useEffectMisc } = React;

const AGENTS = [
  { key: "bias", label: "편향 감지", icon: Icon.shield, desc: "결정에 숨은 편향 신호 탐지" },
  { key: "devil", label: "악마의 변호인", icon: Icon.gavel, desc: "반대 시나리오로 교차 검증" },
  { key: "market", label: "시장 맥락", icon: Icon.globe, desc: "실시간 시세·뉴스 대조" },
  { key: "synth", label: "종합 판정", icon: Icon.scale, desc: "결과를 모아 쉬운 리포트로" },
];

/* ── Loading: 4-agent progress ── */
function LoadingScreen() {
  const [step, setStep] = useStateMisc(0);
  useEffectMisc(() => {
    const id = setInterval(() => setStep((s) => Math.min(s + 1, AGENTS.length)), 720);
    return () => clearInterval(id);
  }, []);
  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100%", padding: "0 20px" }}>
      <div style={{ flex: 1, display: "flex", flexDirection: "column", justifyContent: "center", gap: 28 }}>
        <div style={{ textAlign: "center" }}>
          <div style={{ width: 56, height: 56, margin: "0 auto 18px", position: "relative" }}>
            <svg width="56" height="56" viewBox="0 0 56 56" style={{ animation: "spin 0.9s linear infinite" }}>
              <circle cx="28" cy="28" r="23" fill="none" stroke="var(--cal-hairline)" strokeWidth="5" />
              <circle cx="28" cy="28" r="23" fill="none" stroke="var(--cal-ink)" strokeWidth="5"
                strokeLinecap="round" strokeDasharray="42 110" />
            </svg>
          </div>
          <h2 style={{ margin: 0, fontSize: 20, fontWeight: 700, color: "var(--cal-ink)" }}>AI 에이전트가 분석 중입니다</h2>
          <p style={{ margin: "8px 0 0", fontSize: 14, color: "var(--cal-muted)" }}>실시간 시세·뉴스를 함께 살펴보고 있어요. 잠시만요.</p>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          {AGENTS.map((a, i) => {
            const done = i < step, active = i === step;
            return (
              <div key={a.key} style={{ display: "flex", alignItems: "center", gap: 13, padding: "13px 15px",
                background: active ? "var(--cal-surface-soft)" : "#fff",
                border: `1px solid ${active ? "var(--cal-hairline)" : "var(--cal-hairline-soft)"}`,
                borderRadius: "var(--radius-md)", opacity: done || active ? 1 : 0.5,
                transition: "all 0.3s var(--ease-standard)" }}>
                <span style={{ width: 34, height: 34, borderRadius: 9, display: "inline-flex", alignItems: "center", justifyContent: "center",
                  background: done ? "var(--cal-ink)" : "var(--cal-surface-card)", color: done ? "#fff" : "var(--cal-muted)", flexShrink: 0 }}>
                  {done ? <Icon.check size={18} /> : <a.icon size={18} />}
                </span>
                <span style={{ flex: 1 }}>
                  <span style={{ display: "block", fontSize: 14.5, fontWeight: 600, color: "var(--cal-ink)", whiteSpace: "nowrap" }}>{a.label}</span>
                  <span style={{ fontSize: 12.5, color: "var(--cal-muted)" }}>{a.desc}</span>
                </span>
                <span style={{ fontSize: 12, fontWeight: 600, color: done ? "var(--risk-low-fg)" : active ? "var(--cal-ink)" : "var(--cal-muted-soft)" }}>
                  {done ? "완료" : active ? "분석 중" : "대기"}
                </span>
              </div>
            );
          })}
        </div>
      </div>
      <div style={{ padding: "0 0 24px" }}>
        <Button fullWidth disabled>분석 중…</Button>
      </div>
      <style>{`@keyframes spin{to{transform:rotate(360deg)}}`}</style>
    </div>
  );
}

/* ── Error (graceful, no stack trace) ── */
function ErrorScreen({ onRetry, onPartial }) {
  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100%", padding: "0 20px" }}>
      <div style={{ flex: 1, display: "flex", flexDirection: "column", justifyContent: "center", gap: 20, textAlign: "center" }}>
        <span style={{ width: 60, height: 60, margin: "0 auto", borderRadius: "50%", background: "var(--risk-mid-bg)", color: "var(--risk-mid-fg)",
          display: "inline-flex", alignItems: "center", justifyContent: "center" }}>
          <Icon.alert size={28} />
        </span>
        <div>
          <h2 style={{ margin: 0, fontSize: 20, fontWeight: 700, color: "var(--cal-ink)" }}>분석을 완료하지 못했습니다</h2>
          <p style={{ margin: "10px auto 0", maxWidth: 300, fontSize: 14.5, lineHeight: 1.6, color: "var(--cal-muted)" }}>
            일부 데이터를 불러오지 못했어요. 종목명을 다시 확인하거나, 잠시 후 한 번 더 시도해 주세요.
          </p>
        </div>
        <Card pad={15} style={{ textAlign: "left", background: "var(--cal-surface-soft)", border: "none" }}>
          <div style={{ display: "flex", gap: 10 }}>
            <span style={{ color: "var(--cal-muted)", marginTop: 1 }}><Icon.info size={18} /></span>
            <p style={{ margin: 0, fontSize: 13, lineHeight: 1.55, color: "var(--cal-body)" }}>
              시세 또는 뉴스 한쪽만 실패했다면, <b>받아온 부분만으로</b> 우선 결과를 보여드릴 수 있어요.
            </p>
          </div>
        </Card>
      </div>
      <div style={{ padding: "0 0 24px", display: "flex", flexDirection: "column", gap: 10 }}>
        <Button fullWidth onClick={onRetry} iconLeft={<Icon.refresh size={18} />}>다시 시도하기</Button>
        <Button fullWidth variant="secondary" onClick={onPartial}>가능한 부분만 결과 보기</Button>
      </div>
    </div>
  );
}

/* ── Empty dashboard ── */
function EmptyDashboard({ onGoInput }) {
  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100%" }}>
      <header style={{ padding: "16px 20px 14px", borderBottom: "1px solid var(--cal-hairline)", display: "flex", alignItems: "center", justifyContent: "space-between" }}>
        <span style={{ fontSize: 17, fontWeight: 700, color: "var(--cal-ink)" }}>누적 리포트</span>
        <Badge tone="demo" style={{ padding: "4px 8px", fontSize: 11 }}>데모</Badge>
      </header>
      <div style={{ flex: 1, display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", gap: 18, padding: "0 28px", textAlign: "center" }}>
        <span style={{ width: 64, height: 64, borderRadius: "var(--radius-lg)", background: "var(--cal-surface-card)", color: "var(--cal-muted)",
          display: "inline-flex", alignItems: "center", justifyContent: "center" }}>
          <Icon.inbox size={30} />
        </span>
        <div>
          <h2 style={{ margin: 0, fontSize: 19, fontWeight: 700, color: "var(--cal-ink)" }}>아직 분석한 매매가 없습니다</h2>
          <p style={{ margin: "10px auto 0", maxWidth: 280, fontSize: 14.5, lineHeight: 1.6, color: "var(--cal-muted)" }}>
            매매를 한 건씩 분석할 때마다 여기에 기록이 쌓이고, 편향 패턴과 누적 수익률을 모아 볼 수 있어요.
          </p>
        </div>
        <Button onClick={onGoInput} iconLeft={<Icon.spark size={18} />}>첫 매매 분석하기</Button>
      </div>
    </div>
  );
}

Object.assign(window, { LoadingScreen, ErrorScreen, EmptyDashboard, AGENTS });
