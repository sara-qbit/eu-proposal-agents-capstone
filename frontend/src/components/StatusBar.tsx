"use client";

import { useWorkspace } from "@/lib/workspace";

/** Shows backend / saving errors (typed error messages from the API). */
export default function StatusBar() {
  const { error } = useWorkspace();
  if (!error) return null;
  return (
    <p
      role="alert"
      style={{
        margin: 0,
        padding: "10px 40px",
        background: "#fef2f2",
        color: "#b91c1c",
        fontSize: "14px",
        borderBottom: "1px solid #fecaca",
      }}
    >
      {error}
    </p>
  );
}
