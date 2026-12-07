"use client";

import { useDraftValues } from "@/components/DraftPage";
import ReadOnlyArea from "@/components/ReadOnlyArea";
import SavePageBar from "@/components/SavePageBar";
import FourView from "@/views/FourView";

export default function FourPagePage() {
  const d = useDraftValues("four");
  if (!d) return <main style={{ flex: 1, padding: "40px 32px" }}>Loading…</main>;
  return (
    <div style={{ display: "flex", flex: 1, flexDirection: "column" }}>
      <ReadOnlyArea>
        <FourView v={{ isFour: true, ...d.v }} />
      </ReadOnlyArea>
      <SavePageBar />
      {d.dialog}
    </div>
  );
}
