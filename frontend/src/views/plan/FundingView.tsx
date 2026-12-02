// Converted from the mockup by scripts/mockup_to_jsx.py (texts word for word), then adapted.
// One Planning & Preparation tab, split out of PlanView (ticket 06).
// @ts-nocheck
import React from "react";

export default function FundingView({ v }: { v: any }) {
  return (
    <>


      <h2 style={{margin: "28px 0 0", fontSize: "20px", fontWeight: "600"}}>Funding rules</h2>
      <div style={{marginTop: "12px", display: "flex", flexWrap: "wrap", gap: "12px"}}>
        <div style={{flex: "1 1 240px", borderRadius: "16px", padding: "18px", background: "#eff6ff", border: "1px solid #d4e3fb"}}>
          <p style={{margin: "0", fontSize: "13px", fontWeight: "700", letterSpacing: "0.06em", textTransform: "uppercase", color: "#0b56cc"}}>Funding rate</p>
          <p style={{margin: "6px 0 0", fontSize: "26px", fontWeight: "700", color: "#111827"}}>{v.fr.rateHeadline}</p>
          <p style={{margin: "6px 0 0", fontSize: "14px", lineHeight: "1.5", color: "#374151"}}>{v.fr.rateText}</p>
        </div>
        <div style={{flex: "1 1 240px", borderRadius: "16px", padding: "18px", background: "#fffbeb", border: "1px solid #fde68a"}}>
          <p style={{margin: "0", fontSize: "13px", fontWeight: "700", letterSpacing: "0.06em", textTransform: "uppercase", color: "#b45309"}}>Indirect costs (overheads)</p>
          <p style={{margin: "6px 0 0", fontSize: "26px", fontWeight: "700", color: "#111827"}}>{v.fr.indirectHeadline}</p>
          <p style={{margin: "6px 0 0", fontSize: "14px", lineHeight: "1.5", color: "#374151"}}>{v.fr.indirectText}</p>
        </div>
        <div style={{flex: "1 1 240px", borderRadius: "16px", padding: "18px", background: "#f6f7f9", border: "1px solid #eceef1"}}>
          <p style={{margin: "0", fontSize: "13px", fontWeight: "700", letterSpacing: "0.06em", textTransform: "uppercase", color: "#374151"}}>Eligible costs</p>
          <p style={{margin: "6px 0 0", fontSize: "14px", lineHeight: "1.55", color: "#374151"}}>Real, recorded, needed for the project and spent during it: personnel, travel, equipment, consumables, other goods and services, and subcontracting.</p>
        </div>
      </div>
      {v.fr.note && (<>
        <p style={{margin: "10px 0 0", fontSize: "13px", lineHeight: "1.5", color: "#92400e", background: "#fffbeb", borderRadius: "10px", padding: "8px 12px"}}>{v.fr.note}</p>
      </>)}

      {v.planClosed && (<>
        <div style={{marginTop: "24px", borderRadius: "16px", padding: "18px 20px", background: "#f3f4f6", border: "1.5px solid #d1d5db"}}>
          <p style={{margin: "0", fontSize: "20px", fontWeight: "700", color: "#374151"}}>🔒 Closed call</p>
          <p style={{margin: "6px 0 0", fontSize: "14px", lineHeight: "1.5", color: "#4b5563"}}>You can’t budget for a closed call. Pick an open call above to plan your budget.</p>
        </div>
      </>)}

      {v.planOpen && (<>
        <h2 style={{margin: "32px 0 0", fontSize: "20px", fontWeight: "600"}}>Budget planner</h2>
        <p style={{margin: "6px 0 0", fontSize: "14px", color: "#4b5563"}}>Amounts in euro for the whole project. Indirect costs and EU contribution are calculated for you.</p>
        <div style={{marginTop: "12px", display: "flex", flexDirection: "column", gap: "12px"}}>
          {(v.budgetRows || []).map((b: any, b_i: number) => (<React.Fragment key={b_i}>
            <div style={{border: "1px solid #e5e7eb", borderRadius: "14px", padding: "14px", display: "flex", flexWrap: "wrap", gap: "14px", alignItems: "flex-end"}}>
              <div style={{flex: "1 1 180px", minWidth: "0"}}>
                <p style={{margin: "0", fontSize: "16px", fontWeight: "600"}}>{b.label}</p>
                <p style={{margin: "2px 0 0", fontSize: "13px", color: "#4b5563"}}>{b.kind} · funded at {b.rate}%</p>
              </div>
              <label style={{flex: "1 1 130px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>Personnel €
                <input type="number" min="0" step="1000" value={b.personnel} onChange={b.onPersonnel} style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "8px", padding: "0 10px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827"}} />
              </label>
              <label style={{flex: "1 1 130px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>Other direct €
                <input type="number" min="0" step="1000" value={b.other} onChange={b.onOther} style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "8px", padding: "0 10px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827"}} />
              </label>
              <label style={{flex: "1 1 130px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>Subcontracting €
                <input type="number" min="0" step="1000" value={b.sub} onChange={b.onSub} style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "8px", padding: "0 10px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827"}} />
              </label>
              <div style={{flex: "1 1 220px", display: "flex", gap: "16px", justifyContent: "flex-end", flexWrap: "wrap"}}>
                <div style={{textAlign: "right"}}><p style={{margin: "0", fontSize: "12px", color: "#6b7280"}}>Indirect</p><p style={{margin: "2px 0 0", fontSize: "15px", fontWeight: "600"}}>{b.indirectFmt}</p></div>
                <div style={{textAlign: "right"}}><p style={{margin: "0", fontSize: "12px", color: "#6b7280"}}>Total costs</p><p style={{margin: "2px 0 0", fontSize: "15px", fontWeight: "600"}}>{b.totalFmt}</p></div>
                <div style={{textAlign: "right"}}><p style={{margin: "0", fontSize: "12px", color: "#6b7280"}}>EU contribution</p><p style={{margin: "2px 0 0", fontSize: "15px", fontWeight: "700", color: "#0b56cc"}}>{b.euFmt}</p></div>
              </div>
            </div>
          </React.Fragment>))}
        </div>

        <div style={{marginTop: "16px", borderRadius: "16px", padding: "18px 20px", background: "#0b1f4d", color: "#ffffff", display: "flex", flexWrap: "wrap", gap: "24px", alignItems: "center", justifyContent: "space-between"}}>
          <div><p style={{margin: "0", fontSize: "13px", color: "#c7d4f5"}}>Total project costs</p><p style={{margin: "4px 0 0", fontSize: "24px", fontWeight: "700"}}>{v.totalCostsFmt}</p></div>
          <div><p style={{margin: "0", fontSize: "13px", color: "#c7d4f5"}}>Requested EU contribution</p><p style={{margin: "4px 0 0", fontSize: "24px", fontWeight: "700", color: "#fcd34d"}}>{v.totalEuFmt}</p></div>
          <div><p style={{margin: "0", fontSize: "13px", color: "#c7d4f5"}}>Your own share</p><p style={{margin: "4px 0 0", fontSize: "24px", fontWeight: "700"}}>{v.ownShareFmt}</p></div>
        </div>
        <div aria-live="polite">
          {v.budgetOk && (<>
            <p style={{margin: "10px 0 0", fontSize: "14px", color: "#166534", background: "#f0fdf4", borderRadius: "10px", padding: "8px 12px"}}>✅ {v.budgetMsg}</p>
          </>)}
          {v.budgetOver && (<>
            <p style={{margin: "10px 0 0", fontSize: "14px", color: "#991b1b", background: "#fef2f2", borderRadius: "10px", padding: "8px 12px"}}>⚠️ {v.budgetMsg}</p>
          </>)}
        </div>
      </>)}
      <p style={{margin: "20px 0 0", fontSize: "13px", lineHeight: "1.5", color: "#6b7280"}}>Horizon Europe rates follow the general rules. Digital Europe and CEF figures here are examples; always use the rates in your call documents.</p>
    </>
  );
}
