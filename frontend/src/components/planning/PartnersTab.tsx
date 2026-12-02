"use client";

// 🤝 Best Partners: the ⚛️🤖 Scientific Excellence and 🧭🤖 Project Manager agents size the
// consortium from the call; before they run, the TRL band gives the defaults.

import PartnersView from "@/views/plan/PartnersView";
import { usePlanning } from "./PlanningContext";
import { chatList } from "./useChats";

export default function PartnersTab() {
  const { agent, applyResult, call, chats, elig, focusTitle, isCall, knowsLine, pm, sea, trl } = usePlanning();
  const { band } = trl;

  // from the agents once they ran, else the band defaults
  const coreRoles = sea
    ? sea.core_partners.map((r, i) => ({
        num: i + 1,
        role: r.role,
        org: r.org_type,
        why: r.why,
        skills: [band.skill, ...r.skills].map((k) => ({ t: k })),
      }))
    : [];
  const pMin = sea ? sea.minimum_optimum || coreRoles.length : band.min;
  const pMax = pm ? Math.max(pMin, pm.manageable_maximum) : Math.max(pMin, band.max);
  const optRoles = pm
    ? pm.optional_partners.map((r, i) => ({ num: pMin + i + 1, role: r.role, org: r.org_type, why: r.reason }))  // prettier-ignore
    : [];
  const pmNotes = pm
    ? pm.notes.map((t) => ({ t }))
    : [
        { t: "Partner 1 coordinates. Give every core partner the lead of at least one work package." },  // prettier-ignore
        { t: pMax >= 9 ? `With ${pMax} partners, set up a steering committee and a small executive board.` : `With up to ${pMax} partners, one steering committee is enough.` },  // prettier-ignore
      ];
  const partnersBusy = agent.busy === "best_partners";
  const scope = call?.scope || "";

  const v = {
    targetTitle: elig?.title || "",
    targetUrl: call?.url || "",
    trlLabel: trl.label,
    agNoCall: !isCall,
    agHasCall: isCall,
    scopeText: sea ? sea.scope_summary : scope.slice(0, 600) + (scope.length > 600 ? "…" : ""),
    scopeSource: sea ? "Summary by the Scientific Excellence Agent from the call’s Scope on the EU Funding & Tenders Portal." : call?.source === "example" ? "Example call (the EU Portal was not reachable)." : "From the call’s Scope on the EU Funding & Tenders Portal.",  // prettier-ignore
    scopeNeeds: sea ? sea.expertise.map((n) => ({ t: n.skill + (n.core ? "" : " (optional)") })) : [],
    runPartners: () => agent.run("best_partners", {}, { onResult: applyResult }),
    partnersBusy,
    partnersButton: partnersBusy ? "⚛️🤖 → 🧭🤖 Working…" : sea ? "⚛️🤖 → 🧭🤖 Ask the agents again" : "⚛️🤖 → 🧭🤖 Read the call and propose partners",  // prettier-ignore
    partnersStatus: partnersBusy || agent.busy === "" ? (partnersBusy ? agent.status : sea ? "" : "The agents read the whole call, decide the expertise it needs and size your consortium.") : "",  // prettier-ignore
    pMin,
    pMax,
    bandName: band.name,
    bandText: band.text,
    legalRule: (elig?.conditions || [])[0] || "",
    coreRoles,
    optRoles,
    pmNotes,
    hasSuggestions: !!pm && pm.suggestions.length > 0,
    suggestions: pm?.suggestions || [],
    // chats
    seaKnows: knowsLine,
    seaList: chatList(chats.seaChat),
    seaEmpty: chats.seaChat.length === 0,
    seaDraft: chats.drafts.sea,
    seaOnDraft: (e: React.ChangeEvent<HTMLTextAreaElement>) => chats.setDraft("sea", e.target.value),
    seaSend: () => chats.send("sea", "sea", focusTitle),
    pmList: chatList(chats.pmChat),
    pmEmpty: chats.pmChat.length === 0,
    pmDraft: chats.drafts.pm,
    pmOnDraft: (e: React.ChangeEvent<HTMLTextAreaElement>) => chats.setDraft("pm", e.target.value),
    pmSend: () => chats.send("pm", "pm", ""),
  };
  return <PartnersView v={v} />;
}
