/* global React, ReactDOM, InputScreen, LoadingScreen, ResultScreen, ErrorScreen, EmptyDashboard, Icon */
const { useState: useStateApp, useEffect: useEffectApp } = React;

const DEFAULT_FORM = { ticker: null, side: "buy", price: "", qty: "", date: "", reason: "", emotion: null };

const SCREENS = [
  { k: "input", label: "입력" },
  { k: "loading", label: "처리 중" },
  { k: "result", label: "결과" },
  { k: "error", label: "오류" },
  { k: "empty", label: "빈 상태" },
];

function App() {
  const [screen, setScreen] = useStateApp("input");
  const [form, setForm] = useStateApp(DEFAULT_FORM);
  const [partial, setPartial] = useStateApp(false);

  // input → loading → result
  const submit = () => {
    setScreen("loading");
    setTimeout(() => setScreen("result"), 3100);
  };
  const restart = () => { setForm(DEFAULT_FORM); setPartial(false); setScreen("input"); };

  // keep loading from getting stuck if user jumps via switcher
  useEffectApp(() => {
    if (screen === "loading") {
      const id = setTimeout(() => setScreen("result"), 3100);
      return () => clearTimeout(id);
    }
  }, [screen]);

  let view;
  if (screen === "input") view = <InputScreen form={form} setForm={setForm} onSubmit={submit} loading={false} />;
  else if (screen === "loading") view = <LoadingScreen />;
  else if (screen === "result") view = <ResultScreen form={form} partial={partial} onRestart={restart} onDashboard={() => setScreen("empty")} />;
  else if (screen === "error") view = <ErrorScreen onRetry={restart} onPartial={() => { setPartial(true); setScreen("result"); }} />;
  else view = <EmptyDashboard onGoInput={restart} />;

  return (
    <div className="app-stage">
      <div style={{ width: "100%", maxWidth: "var(--app-w)", display: "flex", flexDirection: "column", gap: 12 }}>
        {/* Demo state switcher — sits on the canvas, outside the device shell */}
        <div className="demo-bar">
          <span style={{ fontSize: 11.5, fontWeight: 700, color: "var(--cal-muted)", letterSpacing: "0.03em", paddingLeft: 4, whiteSpace: "nowrap" }}>데모 흐름</span>
          <div style={{ display: "flex", gap: 4, flex: 1, flexWrap: "wrap", justifyContent: "flex-end" }}>
            {SCREENS.map((s) => {
              const on = screen === s.k;
              return (
                <button key={s.k} onClick={() => { setPartial(false); setScreen(s.k); }} style={{
                  height: 30, padding: "0 11px", borderRadius: "var(--radius-pill)", cursor: "pointer",
                  fontSize: 12.5, fontWeight: 600, border: "none",
                  background: on ? "var(--cal-ink)" : "transparent",
                  color: on ? "#fff" : "var(--cal-muted)",
                  transition: "all var(--dur-fast) var(--ease-standard)",
                }}>{s.label}</button>
              );
            })}
          </div>
        </div>

        <div className="app-shell">
          {view}
        </div>
      </div>
    </div>
  );
}

ReactDOM.createRoot(document.getElementById("root")).render(<App />);
