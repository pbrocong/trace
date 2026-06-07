/* global React */
const { useState, useRef, useEffect } = React;

/* ───────────────────────── Icons (Lucide stroke style: 1.75, round) ───────── */
function Svg({ size = 20, children, style }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round"
      style={{ display: "block", flexShrink: 0, ...style }}>
      {children}
    </svg>
  );
}
const Icon = {
  search: (p) => <Svg {...p}><circle cx="11" cy="11" r="7" /><path d="m21 21-4.3-4.3" /></Svg>,
  up: (p) => <Svg {...p}><path d="M7 17 17 7" /><path d="M8 7h9v9" /></Svg>,
  down: (p) => <Svg {...p}><path d="M7 7 17 17" /><path d="M17 8v9H8" /></Svg>,
  spark: (p) => <Svg {...p}><path d="M12 3v2M12 19v2M5 12H3M21 12h-2M6.3 6.3 4.9 4.9M19.1 19.1l-1.4-1.4M17.7 6.3l1.4-1.4M4.9 19.1l1.4-1.4" /><circle cx="12" cy="12" r="3.2" /></Svg>,
  shield: (p) => <Svg {...p}><path d="M12 3 5 6v5c0 4.2 2.9 7.4 7 9 4.1-1.6 7-4.8 7-9V6l-7-3Z" /></Svg>,
  scale: (p) => <Svg {...p}><path d="M12 3v18M7 7h10M5 7l-2 6h4l-2-6Zm14 0-2 6h4l-2-6Z" /><path d="M5 21h14" /></Svg>,
  globe: (p) => <Svg {...p}><circle cx="12" cy="12" r="9" /><path d="M3 12h18M12 3c2.5 2.7 2.5 15.3 0 18M12 3c-2.5 2.7-2.5 15.3 0 18" /></Svg>,
  gavel: (p) => <Svg {...p}><path d="m14 5 5 5M9.5 9.5 14.5 4.5l5 5L14.5 14.5ZM7 12l5 5M4 21h8M3 18l4-4" /></Svg>,
  arrowLeft: (p) => <Svg {...p}><path d="M19 12H5M12 19l-7-7 7-7" /></Svg>,
  refresh: (p) => <Svg {...p}><path d="M21 12a9 9 0 1 1-3-6.7L21 8" /><path d="M21 3v5h-5" /></Svg>,
  chart: (p) => <Svg {...p}><path d="M3 3v18h18" /><path d="m7 14 3-4 3 3 5-7" /></Svg>,
  doc: (p) => <Svg {...p}><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8Z" /><path d="M14 3v5h5M9 13h6M9 17h6" /></Svg>,
  alert: (p) => <Svg {...p}><path d="M12 9v4M12 17h.01" /><path d="M10.3 3.9 2.4 18a2 2 0 0 0 1.7 3h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z" /></Svg>,
  check: (p) => <Svg {...p}><path d="M20 6 9 17l-5-5" /></Svg>,
  inbox: (p) => <Svg {...p}><path d="M22 12h-6l-2 3h-4l-2-3H2" /><path d="M5.5 5.5 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.5-6.5A2 2 0 0 0 16.8 4H7.2a2 2 0 0 0-1.7 1.5Z" /></Svg>,
  ext: (p) => <Svg {...p}><path d="M15 3h6v6M10 14 21 3M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" /></Svg>,
  cal: (p) => <Svg {...p}><rect x="3" y="4" width="18" height="18" rx="2" /><path d="M16 2v4M8 2v4M3 10h18" /></Svg>,
  info: (p) => <Svg {...p}><circle cx="12" cy="12" r="9" /><path d="M12 11v5M12 8h.01" /></Svg>,
  chevR: (p) => <Svg {...p}><path d="m9 6 6 6-6 6" /></Svg>,
};

/* ───────────────────────── Button ───────── */
function Button({ children, variant = "primary", size = "lg", onClick, disabled, iconLeft, iconRight, fullWidth, style }) {
  const heights = { sm: 36, md: 44, lg: 52 };
  const fs = { sm: 14, md: 15, lg: 16 };
  const base = {
    display: "inline-flex", alignItems: "center", justifyContent: "center", gap: 8,
    fontFamily: "var(--font-sans)", fontWeight: 600, fontSize: fs[size], lineHeight: 1,
    height: heights[size], padding: `0 20px`, borderRadius: "var(--radius-md)",
    border: "1px solid transparent", cursor: disabled ? "not-allowed" : "pointer",
    width: fullWidth ? "100%" : "auto", whiteSpace: "nowrap", userSelect: "none",
    transition: "background var(--dur-fast) var(--ease-standard), border-color var(--dur-fast) var(--ease-standard), opacity var(--dur-fast)",
  };
  const variants = {
    primary: { background: disabled ? "var(--cal-primary-disabled)" : "var(--cal-primary)", color: disabled ? "var(--cal-muted)" : "#fff" },
    secondary: { background: "#fff", color: disabled ? "var(--cal-muted)" : "var(--cal-ink)", borderColor: "var(--cal-hairline)" },
    ghost: { background: "transparent", color: "var(--cal-muted)" },
  };
  const onDown = (e) => { if (disabled) return; if (variant === "primary") e.currentTarget.style.background = "var(--cal-primary-active)"; else e.currentTarget.style.background = "var(--cal-surface-card)"; };
  const onUp = (e) => { if (disabled) return; e.currentTarget.style.background = variants[variant].background; };
  return (
    <button onClick={disabled ? undefined : onClick} disabled={disabled}
      onMouseDown={onDown} onMouseUp={onUp} onMouseLeave={onUp}
      style={{ ...base, ...variants[variant], ...style }}>
      {iconLeft}{children}{iconRight}
    </button>
  );
}

/* ───────────────────────── Badge ───────── */
function Badge({ children, tone = "gray", dot, style }) {
  const tones = {
    gray: { bg: "var(--cal-surface-card)", fg: "var(--cal-body)" },
    low: { bg: "var(--risk-low-bg)", fg: "var(--risk-low-fg)" },
    mid: { bg: "var(--risk-mid-bg)", fg: "var(--risk-mid-fg)" },
    high: { bg: "var(--risk-high-bg)", fg: "var(--risk-high-fg)" },
    demo: { bg: "#f1f0fb", fg: "#6b54c9" },
    up: { bg: "var(--trace-up-soft)", fg: "var(--trace-up)" },
    down: { bg: "var(--trace-down-soft)", fg: "var(--trace-down)" },
    ink: { bg: "var(--cal-primary)", fg: "#fff" },
  };
  const c = tones[tone] || tones.gray;
  return (
    <span style={{ display: "inline-flex", alignItems: "center", gap: 6, background: c.bg, color: c.fg,
      fontSize: 12.5, fontWeight: 600, lineHeight: 1, padding: "6px 11px", borderRadius: "var(--radius-pill)",
      whiteSpace: "nowrap", ...style }}>
      {dot && <span style={{ width: 6, height: 6, borderRadius: "50%", background: "currentColor" }} />}
      {children}
    </span>
  );
}

/* ───────────────────────── Card ───────── */
function Card({ children, pad = 18, style, onClick }) {
  return (
    <div onClick={onClick} style={{ background: "#fff", border: "1px solid var(--cal-hairline)",
      borderRadius: "var(--radius-lg)", padding: pad, ...style }}>
      {children}
    </div>
  );
}

/* ───────────────────────── Field (label + control) ───────── */
function Field({ label, required, hint, children, style }) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 7, minWidth: 0, ...style }}>
      {label && (
        <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 14, fontWeight: 600, color: "var(--cal-ink)" }}>
          {label}
          {required
            ? <span style={{ color: "var(--trace-up)", fontSize: 12, fontWeight: 700, whiteSpace: "nowrap" }}>필수</span>
            : <span style={{ color: "var(--cal-muted-soft)", fontSize: 12, fontWeight: 500, whiteSpace: "nowrap" }}>선택</span>}
        </label>
      )}
      {children}
      {hint && <span style={{ fontSize: 12.5, color: "var(--cal-muted)" }}>{hint}</span>}
    </div>
  );
}

const inputBase = {
  width: "100%", height: 50, padding: "0 14px", background: "#fff",
  border: "1px solid var(--cal-hairline)", borderRadius: "var(--radius-md)",
  fontFamily: "var(--font-sans)", fontSize: 16, color: "var(--cal-ink)", outline: "none",
  transition: "border-color var(--dur-fast), box-shadow var(--dur-fast)",
};
function focusOn(e) { e.currentTarget.style.borderColor = "var(--cal-ink)"; e.currentTarget.style.boxShadow = "0 0 0 3px rgba(17,17,17,0.06)"; }
function focusOff(e) { e.currentTarget.style.borderColor = "var(--cal-hairline)"; e.currentTarget.style.boxShadow = "none"; }

/* ───────────────────────── Segment toggle (매수/매도) ───────── */
function SideToggle({ value, onChange }) {
  const opts = [{ k: "buy", label: "매수" }, { k: "sell", label: "매도" }];
  return (
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4, padding: 4,
      background: "var(--cal-surface-soft)", borderRadius: "var(--radius-md)" }}>
      {opts.map((o) => {
        const active = value === o.k;
        const color = o.k === "buy" ? "var(--trace-up)" : "var(--trace-down)";
        return (
          <button key={o.k} onClick={() => onChange(o.k)} style={{
            height: 42, border: "none", borderRadius: 7, cursor: "pointer",
            fontSize: 15, fontWeight: 700,
            background: active ? "#fff" : "transparent",
            color: active ? color : "var(--cal-muted)",
            boxShadow: active ? "var(--shadow-pill-active)" : "none",
            transition: "all var(--dur-fast) var(--ease-standard)",
          }}>{o.label}</button>
        );
      })}
    </div>
  );
}

/* ───────────────────────── Section heading ───────── */
function SectionTitle({ children, sub }) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 2, marginBottom: 12 }}>
      <div style={{ fontSize: 13, fontWeight: 700, letterSpacing: "0.04em", color: "var(--cal-muted)", textTransform: "uppercase" }}>{children}</div>
      {sub && <div style={{ fontSize: 13, color: "var(--cal-muted-soft)" }}>{sub}</div>}
    </div>
  );
}

Object.assign(window, { Icon, Button, Badge, Card, Field, Field, SideToggle, SectionTitle, inputBase, focusOn, focusOff, useState, useRef, useEffect });
