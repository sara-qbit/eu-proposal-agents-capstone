"use client";

// ⚙️ Model selector (decision 1): top-left of the Overview page only; applies to all agents.

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useErrors } from "@/lib/errors";
import { useWorkspace } from "@/lib/workspace";

type Models = {
  default: string;
  models: { key: string; label: string }[];
  llm_available: boolean;
};

export default function ModelSelector() {
  const { model, setModel } = useWorkspace();
  const { report, dismiss } = useErrors();
  const [open, setOpen] = useState(false);
  const [data, setData] = useState<Models | null>(null);

  useEffect(() => {
    const load = () =>
      api<Models>("/api/models")
        .then((m) => {
          setData(m);
          dismiss("models");
        })
        .catch((e) => {
          setData(null);
          report("models", "The list of models could not be loaded", e, load);
        });
    load();
  }, [report, dismiss]);

  const label = data?.models.find((m) => m.key === model)?.label || model;
  return (
    <div style={{ position: "relative", display: "inline-block" }}>
      <button
        type="button"
        aria-expanded={open}
        aria-haspopup="listbox"
        onClick={() => setOpen(!open)}
        style={{
          minHeight: "36px",
          padding: "0 12px",
          borderRadius: "10px",
          border: "1px solid #e5e7eb",
          background: "#f6f7f9",
          font: "inherit",
          fontSize: "14px",
          color: "#374151",
          cursor: "pointer",
        }}
      >
        ⚙️ Model: {label}
      </button>
      {open && data && (
        <ul
          role="listbox"
          aria-label="Model"
          style={{
            position: "absolute",
            zIndex: 10,
            top: "40px",
            left: 0,
            margin: 0,
            padding: "6px",
            listStyle: "none",
            background: "#ffffff",
            border: "1px solid #e5e7eb",
            borderRadius: "12px",
            boxShadow: "0 8px 24px rgba(17,24,39,0.12)",
            minWidth: "220px",
          }}
        >
          {data.models.map((m) => (
            <li key={m.key}>
              <button
                type="button"
                role="option"
                aria-selected={m.key === model}
                onClick={() => {
                  setModel(m.key);
                  setOpen(false);
                }}
                style={{
                  width: "100%",
                  textAlign: "left",
                  minHeight: "36px",
                  padding: "0 10px",
                  border: "none",
                  borderRadius: "8px",
                  background: m.key === model ? "#eff6ff" : "transparent",
                  font: "inherit",
                  fontSize: "14px",
                  fontWeight: m.key === model ? 600 : 400,
                  cursor: "pointer",
                }}
              >
                {m.label}
                {m.key === data.default ? " (default)" : ""}
              </button>
            </li>
          ))}
          <li style={{ padding: "6px 10px 2px", fontSize: "12px", color: "#6b7280" }}>
            All models run through OpenRouter. The choice applies to all agents.
          </li>
        </ul>
      )}
      {data && !data.llm_available && (
        <p style={{ margin: "6px 0 0", fontSize: "12px", color: "#b45309" }}>
          No AI connection: agents run in preview mode.
        </p>
      )}
    </div>
  );
}
