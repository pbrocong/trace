/* global React, Icon, Button, Badge, Card, Field, SideToggle, SectionTitle, inputBase, focusOn, focusOff */
const { useState: useStateIn, useRef: useRefIn, useEffect: useEffectIn } = React;

/* Clearly-fictional demo ticker directory (no real companies / codes) */
const DEMO_TICKERS = [
  { name: "가온전자", code: "데모 001", sector: "반도체", hue: "#fb923c" },
  { name: "한빛소재", code: "데모 002", sector: "소재", hue: "#8b5cf6" },
  { name: "도담바이오", code: "데모 003", sector: "제약·바이오", hue: "#34d399" },
  { name: "새벽모빌리티", code: "데모 004", sector: "운송", hue: "#ec4899" },
  { name: "너울게임즈", code: "데모 005", sector: "게임", hue: "#3b82f6" },
  { name: "푸른에너지", code: "데모 006", sector: "에너지", hue: "#f59e0b" },
];
const EMOTIONS = ["확신", "불안", "조급함(FOMO)", "기대", "후회", "공포", "욕심"];

function Logo({ t, size = 36 }) {
  return (
    <span style={{ width: size, height: size, borderRadius: "50%", flexShrink: 0,
      background: t.hue, color: "#fff", fontWeight: 700, fontSize: size * 0.42,
      display: "inline-flex", alignItems: "center", justifyContent: "center" }}>
      {t.name[0]}
    </span>
  );
}

function InputScreen({ form, setForm, onSubmit, loading }) {
  const [open, setOpen] = useStateIn(false);
  const [q, setQ] = useStateIn(form.ticker ? form.ticker.name : "");
  const boxRef = useRefIn(null);

  useEffectIn(() => {
    const h = (e) => { if (boxRef.current && !boxRef.current.contains(e.target)) setOpen(false); };
    document.addEventListener("mousedown", h);
    return () => document.removeEventListener("mousedown", h);
  }, []);

  const matches = DEMO_TICKERS.filter((t) => t.name.includes(q) || q === "");
  const ticker = form.ticker;
  const valid = ticker && form.price && form.qty && form.date;

  const set = (k, v) => setForm((f) => ({ ...f, [k]: v }));
  const toggleEmotion = (e) => set("emotion", form.emotion === e ? null : e);

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100%" }}>
      {/* App header */}
      <header style={{ padding: "16px 20px 14px", borderBottom: "1px solid var(--cal-hairline)" }}>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 9 }}>
            <span style={{ width: 26, height: 26, borderRadius: 7, background: "var(--cal-primary)", color: "#fff",
              display: "inline-flex", alignItems: "center", justifyContent: "center" }}>
              <Icon.spark size={16} />
            </span>
            <span style={{ fontSize: 19, fontWeight: 800, letterSpacing: "-0.02em", color: "var(--cal-ink)" }}>TRACE</span>
            <Badge tone="demo" style={{ padding: "4px 8px", fontSize: 11 }}>데모</Badge>
          </div>
          <span style={{ fontSize: 12.5, color: "var(--cal-muted)" }}>매매 편향 점검</span>
        </div>
        <p style={{ margin: "12px 2px 0", fontSize: 15, lineHeight: 1.5, color: "var(--cal-body)" }}>
          끝낸 매매 한 건을 적어 보세요. <b style={{ color: "var(--cal-ink)" }}>AI 4-에이전트</b>가 시세·뉴스와 함께
          내 결정에 숨은 <b style={{ color: "var(--cal-ink)" }}>행동 편향</b>을 쉬운 말로 짚어 드려요.
        </p>
      </header>

      {/* Scrollable form */}
      <div className="app-scroll" style={{ padding: "18px 20px 120px", display: "flex", flexDirection: "column", gap: 18 }}>
        {/* 종목 autocomplete */}
        <Field label="종목명" required hint="데모용 예시 종목 중에서 골라 보세요.">
          <div ref={boxRef} style={{ position: "relative" }}>
            <div style={{ ...inputBase, display: "flex", alignItems: "center", gap: 10, padding: "0 12px" }}
              onClick={() => setOpen(true)}>
              {ticker ? <Logo t={ticker} size={28} /> : <span style={{ color: "var(--cal-muted)" }}><Icon.search size={20} /></span>}
              <input value={q} placeholder="예: 종목명 입력 (가온전자 …)"
                onChange={(e) => { setQ(e.target.value); set("ticker", null); setOpen(true); }}
                onFocus={(e) => { focusOn({ currentTarget: e.currentTarget.parentNode }); setOpen(true); }}
                onBlur={(e) => focusOff({ currentTarget: e.currentTarget.parentNode })}
                style={{ border: "none", outline: "none", flex: 1, fontSize: 16, background: "transparent", color: "var(--cal-ink)", minWidth: 0 }} />
              {ticker && <Badge tone="gray" style={{ fontSize: 11, padding: "4px 8px" }}>{ticker.code}</Badge>}
            </div>
            {open && (
              <div className="fade-in" style={{ position: "absolute", top: 56, left: 0, right: 0, zIndex: 20,
                background: "#fff", border: "1px solid var(--cal-hairline)", borderRadius: "var(--radius-md)",
                boxShadow: "var(--shadow-md)", overflow: "hidden", maxHeight: 244, overflowY: "auto" }}>
                <div style={{ padding: "8px 14px", fontSize: 11.5, fontWeight: 600, color: "var(--cal-muted-soft)", borderBottom: "1px solid var(--cal-hairline-soft)" }}>
                  데모용 예시 종목 · 실제 상장사 아님
                </div>
                {matches.length === 0 && (
                  <div style={{ padding: "16px 14px", fontSize: 14, color: "var(--cal-muted)" }}>일치하는 예시 종목이 없어요.</div>
                )}
                {matches.map((t) => (
                  <button key={t.code} onMouseDown={() => { set("ticker", t); setQ(t.name); setOpen(false); }}
                    style={{ width: "100%", display: "flex", alignItems: "center", gap: 11, padding: "11px 14px",
                      background: "transparent", border: "none", cursor: "pointer", textAlign: "left" }}
                    onMouseEnter={(e) => e.currentTarget.style.background = "var(--cal-surface-soft)"}
                    onMouseLeave={(e) => e.currentTarget.style.background = "transparent"}>
                    <Logo t={t} size={32} />
                    <span style={{ flex: 1 }}>
                      <span style={{ display: "block", fontSize: 15, fontWeight: 600, color: "var(--cal-ink)" }}>{t.name}</span>
                      <span style={{ fontSize: 12.5, color: "var(--cal-muted)" }}>{t.sector} · {t.code}</span>
                    </span>
                    <span style={{ color: "var(--cal-muted-soft)" }}><Icon.chevR size={16} /></span>
                  </button>
                ))}
              </div>
            )}
          </div>
        </Field>

        {/* 매수/매도 */}
        <Field label="매수 / 매도" required>
          <SideToggle value={form.side} onChange={(v) => set("side", v)} />
        </Field>

        {/* 매매가 + 수량 */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
          <Field label="매매가" required>
            <div style={{ ...inputBase, display: "flex", alignItems: "center", padding: "0 14px" }}>
              <input className="num" value={form.price} inputMode="numeric" placeholder="0"
                onChange={(e) => set("price", e.target.value.replace(/[^\d]/g, ""))}
                onFocus={(e) => focusOn({ currentTarget: e.currentTarget.parentNode })}
                onBlur={(e) => focusOff({ currentTarget: e.currentTarget.parentNode })}
                style={{ border: "none", outline: "none", flex: 1, fontSize: 16, background: "transparent", color: "var(--cal-ink)", minWidth: 0, textAlign: "right" }} />
              <span style={{ fontSize: 14, color: "var(--cal-muted)", marginLeft: 6 }}>원</span>
            </div>
          </Field>
          <Field label="수량" required>
            <div style={{ ...inputBase, display: "flex", alignItems: "center", padding: "0 14px" }}>
              <input className="num" value={form.qty} inputMode="numeric" placeholder="0"
                onChange={(e) => set("qty", e.target.value.replace(/[^\d]/g, ""))}
                onFocus={(e) => focusOn({ currentTarget: e.currentTarget.parentNode })}
                onBlur={(e) => focusOff({ currentTarget: e.currentTarget.parentNode })}
                style={{ border: "none", outline: "none", flex: 1, fontSize: 16, background: "transparent", color: "var(--cal-ink)", minWidth: 0, textAlign: "right" }} />
              <span style={{ fontSize: 14, color: "var(--cal-muted)", marginLeft: 6 }}>주</span>
            </div>
          </Field>
        </div>

        {/* 거래일자 */}
        <Field label="거래일자" required>
          <div style={{ ...inputBase, display: "flex", alignItems: "center", gap: 10, padding: "0 14px" }}>
            <span style={{ color: "var(--cal-muted)" }}><Icon.cal size={19} /></span>
            <input type="date" value={form.date}
              onChange={(e) => set("date", e.target.value)}
              onFocus={(e) => focusOn({ currentTarget: e.currentTarget.parentNode })}
              onBlur={(e) => focusOff({ currentTarget: e.currentTarget.parentNode })}
              style={{ border: "none", outline: "none", flex: 1, fontSize: 16, background: "transparent", color: form.date ? "var(--cal-ink)" : "var(--cal-muted)", minWidth: 0 }} />
          </div>
        </Field>

        {/* 매매 근거 */}
        <Field label="매매 근거" hint="왜 이 매매를 했는지 편하게 적어 주세요. 편향 판단의 핵심 단서가 돼요.">
          <textarea value={form.reason} placeholder="예: 급등 소식을 보고 더 오를 것 같아서 따라 샀어요."
            onChange={(e) => set("reason", e.target.value)}
            onFocus={focusOn} onBlur={focusOff}
            style={{ ...inputBase, height: 88, padding: "12px 14px", resize: "none", lineHeight: 1.5 }} />
        </Field>

        {/* 감정 태그 */}
        <Field label="그때의 감정" hint="가장 가까운 감정 하나를 골라 주세요.">
          <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
            {EMOTIONS.map((e) => {
              const on = form.emotion === e;
              return (
                <button key={e} onClick={() => toggleEmotion(e)} style={{
                  height: 38, padding: "0 14px", borderRadius: "var(--radius-pill)", cursor: "pointer",
                  fontSize: 13.5, fontWeight: 600,
                  border: `1px solid ${on ? "var(--cal-ink)" : "var(--cal-hairline)"}`,
                  background: on ? "var(--cal-ink)" : "#fff",
                  color: on ? "#fff" : "var(--cal-body)",
                  transition: "all var(--dur-fast) var(--ease-standard)",
                }}>{e}</button>
              );
            })}
          </div>
        </Field>
      </div>

      {/* Sticky CTA */}
      <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, padding: "12px 20px 18px",
        background: "linear-gradient(to top, #fff 72%, rgba(255,255,255,0))", borderTop: "1px solid var(--cal-hairline)" }}>
        <Button fullWidth disabled={!valid || loading}
          onClick={onSubmit}
          iconLeft={!loading && <Icon.spark size={18} />}>
          {loading ? "분석 중…" : "분석하기"}
        </Button>
        {!valid && <p style={{ margin: "8px 0 0", textAlign: "center", fontSize: 12, color: "var(--cal-muted-soft)" }}>필수 항목(종목·매매가·수량·일자)을 채우면 활성화돼요.</p>}
      </div>
    </div>
  );
}

Object.assign(window, { InputScreen, DEMO_TICKERS, EMOTIONS, Logo });
