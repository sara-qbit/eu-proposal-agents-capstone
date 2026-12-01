"use client";

// 🧠 Long-term memory: facts and preferences the agents saved with `remember`.

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useWorkspace } from "@/lib/workspace";

type Memory = { id: string; fact: string };

export default function MemoryPanel() {
  const { ws } = useWorkspace();
  const [items, setItems] = useState<Memory[]>([]);
  const id = ws?.id;

  useEffect(() => {
    if (!id) return;
    const load = () => api<Memory[]>(`/api/workspaces/${id}/memories`).then(setItems).catch(() => {});
    load();
    const t = setInterval(load, 15000);
    return () => clearInterval(t);
  }, [id]);

  if (!id) return null;
  return (
    <section
      aria-label="Memory"
      style={{ marginTop: "8px", border: "1px solid #e5e7eb", borderRadius: "16px", padding: "14px 16px", background: "#f9fafb" }}  // prettier-ignore
    >
      <p style={{ margin: 0, fontSize: "15px", fontWeight: 600 }}>🧠 Memory</p>
      <p style={{ margin: "2px 0 0", fontSize: "13px", color: "#6b7280" }}>
        Decisions and preferences the agents remember for this workspace. Tell them in the chat,
        e.g. “Remember: we focus on Nordic hospitals”.
      </p>
      {items.length === 0 ? (
        <p style={{ margin: "8px 0 0", fontSize: "13px", color: "#6b7280" }}>Nothing saved yet.</p>
      ) : (
        <ul style={{ margin: "8px 0 0", paddingLeft: "18px", fontSize: "14px", lineHeight: 1.6 }}>
          {items.map((m) => (
            <li key={m.id}>
              {m.fact}{" "}
              <button
                type="button"
                aria-label={`Forget: ${m.fact}`}
                onClick={() =>
                  api<Memory[]>(`/api/workspaces/${id}/memories/${m.id}`, { method: "DELETE" }).then(setItems)  // prettier-ignore
                }
                style={{ background: "none", border: "none", color: "#b91c1c", cursor: "pointer", font: "inherit", fontSize: "13px" }}  // prettier-ignore
              >
                Forget
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
