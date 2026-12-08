"use client";

import { useDraftValues } from "@/components/DraftPage";
import ReadOnlyArea from "@/components/ReadOnlyArea";
import SavePageBar from "@/components/SavePageBar";
import PagerView from "@/views/PagerView";

export default function PagerPage() {
  const d = useDraftValues("pager");
  if (!d) return <main style={{ flex: 1, padding: "40px 32px" }}>Loading…</main>;
  return (
    <div style={{ display: "flex", flex: 1, flexDirection: "column" }}>
      <ReadOnlyArea>
        <PagerView v={{ isPager: true, ...d.v, pagerGen: d.own.gen, pagerBusy: d.own.busy, pagerNote: d.own.note, pagerHas: d.own.has, pagerStale: d.own.stale, pagerTitle: d.own.title, pagerFor: d.own.for, pagerSections: d.own.sections }} />  {/* prettier-ignore */}
      </ReadOnlyArea>
      <SavePageBar />
      {d.dialog}
    </div>
  );
}
