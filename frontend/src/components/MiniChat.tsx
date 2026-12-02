"use client";

// A compact chat box that shares an agent's conversation (e.g. SEA on the 🌍 Impact tab).

// "notice": the fallback model wrote the answer above it
type Msg = { role: "user" | "agent" | "notice"; text: string };

export default function MiniChat({
  title,
  hint,
  messages,
  draft,
  onDraft,
  onSend,
  busy,
}: {
  title: string;
  hint: string;
  messages: Msg[];
  draft: string;
  onDraft: (v: string) => void;
  onSend: () => void;
  busy: boolean;
}) {
  const recent = messages.slice(-6);
  return (
    <section aria-label={title} style={{ marginTop: "18px", border: "1px solid #ddd6fe", borderRadius: "16px", overflow: "hidden" }}>  {/* prettier-ignore */}
      <div style={{ padding: "10px 14px", background: "#faf5ff", borderBottom: "1px solid #ddd6fe" }}>
        <p style={{ margin: 0, fontSize: "15px", fontWeight: 600 }}>💬 {title}</p>
        <p style={{ margin: "2px 0 0", fontSize: "13px", color: "#4b5563" }}>{hint}</p>
      </div>
      <div aria-live="polite" style={{ padding: "12px 14px", display: "flex", flexDirection: "column", gap: "8px", maxHeight: "300px", overflowY: "auto" }}>  {/* prettier-ignore */}
        {recent.length === 0 && (
          <p style={{ margin: 0, fontSize: "14px", color: "#6b7280" }}>
            Try: “Who are the Lead Users for this call, and how do we involve them?”
          </p>
        )}
        {recent.map((m, i) => (
          <p
            key={i}
            style={{ margin: 0, alignSelf: m.role === "user" ? "flex-end" : "flex-start", maxWidth: "85%", whiteSpace: "pre-wrap", fontSize: "14px", lineHeight: 1.5, padding: "8px 12px", borderRadius: "12px", background: m.role === "user" ? "#0b62e8" : "#f3f0ff", color: m.role === "user" ? "#ffffff" : "#1f2937" }}  // prettier-ignore
          >
            {m.role === "notice" ? `⚠️ ${m.text}` : m.text}
          </p>
        ))}
      </div>
      <div style={{ display: "flex", gap: "8px", padding: "10px 14px", borderTop: "1px solid #eee" }}>
        <label style={{ flex: 1 }}>
          <span style={{ position: "absolute", width: 1, height: 1, overflow: "hidden", clip: "rect(0 0 0 0)" }}>Message</span>  {/* prettier-ignore */}
          <textarea
            rows={2}
            value={draft}
            onChange={(e) => onDraft(e.target.value)}
            placeholder="Write to the agent…"
            style={{ width: "100%", boxSizing: "border-box", border: "1px solid #d1d5db", borderRadius: "10px", padding: "8px 10px", font: "inherit", fontSize: "14px" }}  // prettier-ignore
          />
        </label>
        <button
          type="button"
          onClick={onSend}
          disabled={busy}
          style={{ flex: "none", minHeight: "44px", padding: "0 16px", borderRadius: "12px", border: "none", background: "#6d28d9", color: "#ffffff", font: "inherit", fontWeight: 600, cursor: "pointer" }}  // prettier-ignore
        >
          Send
        </button>
      </div>
    </section>
  );
}
