// Converted from the mockup by scripts/mockup_to_jsx.py (texts word for word), then adapted.
// One Planning & Preparation tab, split out of PlanView (ticket 06).
import React from "react";

import type { OnClick, ViewProps } from "../viewProps";

export type FundingVals = {
  fr: Record<string, string | number | boolean | undefined>;
  goFin: OnClick;
};

export default function FundingView({ v }: ViewProps<FundingVals>) {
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

      <div style={{marginTop: "24px", borderRadius: "16px", padding: "18px 20px", background: "#f5f9ff", border: "1px solid #d4e3fb", display: "flex", flexWrap: "wrap", gap: "12px", alignItems: "center", justifyContent: "space-between"}}>
        <p style={{margin: "0", fontSize: "15px", lineHeight: "1.5", color: "#374151"}}>The budget planner is in 🧾 Financial Administration/Budget, with each partner’s costs, the EU contribution and the check against the call’s budget.</p>
        <button type="button" onClick={v.goFin} style={{minHeight: "44px", padding: "0 18px", borderRadius: "12px", border: "none", background: "#0b62e8", font: "inherit", fontSize: "15px", fontWeight: "600", color: "#ffffff", cursor: "pointer"}}>Open the budget</button>
      </div>
      <p style={{margin: "20px 0 0", fontSize: "13px", lineHeight: "1.5", color: "#6b7280"}}>Horizon Europe rates follow the general rules. Digital Europe and CEF figures here are examples; always use the rates in your call documents.</p>
    </>
  );
}
