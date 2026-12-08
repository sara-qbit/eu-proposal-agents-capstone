// Converted from the mockup by scripts/mockup_to_jsx.py (texts word for word), then adapted.
import React from "react";

import type { DraftVals, ViewProps } from "./viewProps";

export type FourVals = DraftVals<"four"> & { isFour: boolean };

export default function FourView({ v }: ViewProps<FourVals>) {
  return (
    <>
{v.isFour && (<>
  <main style={{flex: "1", padding: "40px 32px 64px"}}>
    <div style={{maxWidth: "960px", margin: "0 auto"}}>
      <h1 style={{margin: "0", fontSize: "36px", fontWeight: "600", letterSpacing: "-0.02em", lineHeight: "1.2", display: "flex", alignItems: "center", gap: "14px"}}><span aria-hidden="true" style={{fontSize: "40px"}}>📑</span> Four Page Proposal</h1>
      <p style={{margin: "12px 0 0", fontSize: "16px", lineHeight: "1.6", color: "#4b5563", maxWidth: "700px"}}>A four-page draft that covers the three evaluation criteria: Excellence, Impact, and Quality and efficiency of the implementation.</p>
      <div style={{marginTop: "20px", display: "flex", flexWrap: "wrap", gap: "12px", alignItems: "flex-end"}}>
        <label style={{flex: "1 1 320px", maxWidth: "460px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "14px", fontWeight: "600", color: "#374151"}}>Your call
          <select value={v.target} onChange={v.onTarget} style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "10px", padding: "0 10px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827", background: "#ffffff", maxWidth: "100%"}}>
            <optgroup label="General Horizon Europe rules">
              <option value="gen-RIA">General rules · RIA</option>
              <option value="gen-IA">General rules · IA</option>
              <option value="gen-CSA">General rules · CSA</option>
            </optgroup>
            <optgroup label="A specific call">
              {(v.callOptions || []).map((o) => (<option key={o.id} value={o.id}>{o.label}</option>))}
            </optgroup>
          </select>
        </label>
      </div>
      <div style={{marginTop: "16px", display: "flex", flexWrap: "wrap", gap: "10px"}}>
        <span style={{display: "inline-flex", alignItems: "center", gap: "8px", padding: "8px 12px", borderRadius: "12px", background: "#faf5ff", border: "1px solid #ddd6fe", fontSize: "14px", fontWeight: "600", color: "#5b21b6"}}>⚛️🤖 Scientific Excellence Agent <span style={{fontWeight: "400", color: "#6d28d9"}}>writes the science and impact</span></span>
        <span style={{display: "inline-flex", alignItems: "center", gap: "8px", padding: "8px 12px", borderRadius: "12px", background: "#ecfeff", border: "1px solid #a5f3fc", fontSize: "14px", fontWeight: "600", color: "#155e75"}}>🧭🤖 Project Manager Agent <span style={{fontWeight: "400", color: "#0e7490"}}>writes the work plan, consortium and budget</span></span>
      </div>
      <div style={{marginTop: "12px", borderRadius: "16px", padding: "14px 16px", background: "#f6f7f9", fontSize: "13px", lineHeight: "1.55", color: "#374151"}}>
        <strong>Uses everything you prepared:</strong> {v.docInputs}
      </div>
      <button type="button" onClick={v.fourGen} style={{marginTop: "18px", display: "inline-flex", alignItems: "center", gap: "10px", minHeight: "52px", padding: "0 24px", borderRadius: "14px", border: "none", background: "#6d28d9", font: "inherit", fontSize: "16px", fontWeight: "700", color: "#ffffff", cursor: "pointer", textAlign: "left"}}>✨ Generate Four Page Proposal for “{v.callName}”</button>
      <div aria-live="polite">
        {v.fourBusy && (<><p style={{margin: "14px 0 0", fontSize: "15px", color: "#6d28d9"}}>{v.busyText}</p></>)}
        {v.fourNote && (<><p style={{margin: "14px 0 0", fontSize: "13px", lineHeight: "1.5", color: "#92400e", background: "#fffbeb", borderRadius: "10px", padding: "8px 12px"}}>{v.fourNote}</p></>)}
        {v.fourStale && (<><p style={{margin: "10px 0 0", fontSize: "13px", color: "#b45309"}}>This draft was made for another call. Generate again for the selected one.</p></>)}
      </div>
      {v.review}
      {v.fourHas && (<>
        <article style={{marginTop: "20px", border: "1px solid #e5e7eb", borderRadius: "18px", padding: "28px", background: "#ffffff", boxShadow: "0 1px 2px rgba(0,0,0,0.04)"}}>
          <p style={{margin: "0", fontSize: "12px", fontWeight: "700", letterSpacing: "0.08em", textTransform: "uppercase", color: "#6d28d9"}}>Four Page Proposal · {v.statusLabel}</p>
          <h2 style={{margin: "6px 0 0", fontSize: "24px", fontWeight: "700", lineHeight: "1.3"}}>{v.fourTitle}</h2>
          <p style={{margin: "4px 0 0", fontSize: "13px", color: "#6b7280"}}>For: {v.fourFor}</p>
          <p role="note" style={{margin: "10px 0 0", display: "inline-block", fontSize: "12px", fontWeight: "700", padding: "4px 10px", borderRadius: "999px", background: "#fef3c7", color: "#92400e"}}>⚠️ AI-generated draft, check before submitting</p>
          {(v.fourSections || []).map((sec, sec_i) => (<React.Fragment key={sec_i}>
            <section style={{marginTop: "20px"}}>
              <div style={{display: "flex", flexWrap: "wrap", alignItems: "center", gap: "8px"}}>
                <h3 style={{margin: "0", fontSize: "17px", fontWeight: "700", color: "#111827"}}>{sec.heading}</h3>
                {sec.bySea && (<><span style={{fontSize: "11px", fontWeight: "700", padding: "3px 8px", borderRadius: "999px", background: "#ede9fe", color: "#5b21b6"}}>⚛️🤖 Scientific Excellence Agent</span></>)}
                {sec.byAuto && (<><span style={{fontSize: "11px", fontWeight: "700", padding: "3px 8px", borderRadius: "999px", background: "#f3f4f6", color: "#374151"}}>📊 From your call and budget data</span></>)}
                {sec.byPm && (<><span style={{fontSize: "11px", fontWeight: "700", padding: "3px 8px", borderRadius: "999px", background: "#cffafe", color: "#155e75"}}>🧭🤖 Project Manager Agent</span></>)}
              </div>
              {(sec.paras || []).map((pa, pa_i) => (<React.Fragment key={pa_i}><p style={{margin: "6px 0 0", fontSize: "15px", lineHeight: "1.65", color: "#1f2937", whiteSpace: "pre-wrap"}}>{pa.t}</p></React.Fragment>))}
            </section>
          </React.Fragment>))}
        </article>
      </>)}
    </div>
  </main>
</>)}
    </>
  );
}
