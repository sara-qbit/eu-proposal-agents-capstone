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
        <FourView v={{ isFour: true, ...d.v, fourGen: d.own.gen, fourBusy: d.own.busy, fourNote: d.own.note, fourHas: d.own.has, fourStale: d.own.stale, fourTitle: d.own.title, fourFor: d.own.for, fourSections: d.own.sections }} />  {/* prettier-ignore */}
      </ReadOnlyArea>
      <SavePageBar />
      {d.dialog}
    </div>
  );
}
