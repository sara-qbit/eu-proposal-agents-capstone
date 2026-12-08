// Converted from the mockup by scripts/mockup_to_jsx.py (texts word for word), then adapted.
// One Planning & Preparation tab, split out of PlanView (ticket 06).
import React from "react";

import type { ChatMsg, OnChange, Slot, ViewProps } from "../viewProps";

export type IdeaCard = { num: number; title: string; summary: string; buildsOn: string; beyond: string; excellence: string; citations: string[]; unverifiedCitations: string[]; pubList: { t: string }[]; discuss: () => void };  // prettier-ignore
export type KeyQuestion = { num: number; q: string; hint: string; killer: boolean; value: string; onChange: OnChange<HTMLTextAreaElement>; ans: string; hasAns: boolean; busy: boolean; askLabel: string; ask: () => void };  // prettier-ignore
export type IdeaVals = {
  targetTitle: string;
  seaKnows: string;
  // TRL
  trlStart: string;
  trlTarget: string;
  onTrlStart: OnChange<HTMLSelectElement>;
  onTrlTarget: OnChange<HTMLSelectElement>;
  trlNote: string;
  trlSteps: { n: number; color: string; weight: string }[];
  trlSummary: string;
  // what the agents are fed
  projects: { name: string; result: string; remove: () => void }[];
  newProjName: string;
  newProjResult: string;
  onNewProjName: OnChange;
  onNewProjResult: OnChange;
  addProject: () => void;
  pubs: string;
  onPubs: OnChange<HTMLTextAreaElement>;
  extra: string;
  onExtra: OnChange<HTMLTextAreaElement>;
  // ideas
  genIdeas: () => void;
  ideasThinking: boolean;
  ideasStatus: string;
  ideaNote: string;
  ideas: IdeaCard[];
  ideaAssessPanel: Slot;
  // key questions
  kqs: KeyQuestion[];
  kqNote: string;
  kqAskAll: () => void;
  // chat
  chat: ChatMsg[];
  chatEmpty: boolean;
  chatDraft: string;
  onChatDraft: OnChange<HTMLTextAreaElement>;
  sendChat: () => void;
  chatContext: string;
};

export default function IdeaView({ v }: ViewProps<IdeaVals>) {
  return (
    <>
        <div style={{marginTop: "28px", display: "flex", alignItems: "center", gap: "14px", flexWrap: "wrap"}}>
          <svg width="56" height="48" viewBox="0 0 56 48" aria-hidden="true" style={{flex: "none"}}>
            <g className="ck-bot">
              <line x1="20" y1="4" x2="20" y2="9" stroke="#111827" strokeWidth="2" strokeLinecap="round"></line>
              <circle cx="20" cy="3.5" r="2.5" fill="#a855f7"></circle>
              <rect x="7" y="9" width="26" height="20" rx="6" fill="#111827"></rect>
              <circle cx="14" cy="18" r="2.2" fill="#ffffff"></circle>
              <circle cx="26" cy="18" r="2.2" fill="#ffffff"></circle>
              <path d="M14 23.5 Q20 26.5 26 23.5" stroke="#ffffff" strokeWidth="1.5" fill="none" strokeLinecap="round"></path>
              <rect x="11" y="30" width="18" height="14" rx="4" fill="#111827"></rect>
            </g>
            <circle className="pl-coin" cx="44" cy="14" r="8" fill="#fde68a"></circle>
            <path d="M41 22 h6 M42 25 h4" stroke="#b45309" strokeWidth="1.6" strokeLinecap="round"></path>
            <path d="M44 9 v3 M40 14 h-2 M50 14 h-2" stroke="#b45309" strokeWidth="1.4" strokeLinecap="round"></path>
          </svg>
          <div style={{minWidth: "0", flex: "1 1 300px"}}>
            <h2 style={{margin: "0", fontSize: "20px", fontWeight: "600"}}>Scientific Excellence Agent <span aria-hidden="true">🔬</span></h2>
            <p style={{margin: "4px 0 0", fontSize: "14px", lineHeight: "1.5", color: "#4b5563"}}>Partners feed the agent with projects and publications whose results you can build on. It proposes ideas with strong Excellence, and you can discuss them with it.</p>
          </div>
        </div>
        {v.ideaAssessPanel}

        <div style={{marginTop: "16px", border: "1px solid #e5e7eb", borderRadius: "18px", padding: "18px"}}>
          <div style={{display: "flex", flexWrap: "wrap", gap: "12px", alignItems: "flex-end", justifyContent: "space-between"}}>
            <div>
              <p style={{margin: "0", fontSize: "15px", fontWeight: "600"}}>Technology Readiness Level: from initial to targeted</p>
              <p style={{margin: "4px 0 0", fontSize: "13px", color: "#4b5563"}}>{v.trlSummary}</p>
              <p data-testid="trl-note" style={{margin: "6px 0 0", fontSize: "13px", lineHeight: "1.5", color: "#1e3a8a", background: "#eff6ff", borderRadius: "8px", padding: "6px 10px"}}>{v.trlNote}</p>
            </div>
            <div style={{display: "flex", flexWrap: "wrap", gap: "10px"}}>
              <label style={{display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>Initial TRL
                <select value={v.trlStart} onChange={v.onTrlStart} style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "10px", padding: "0 10px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827", background: "#ffffff"}}>
                  <option value="1">TRL 1</option><option value="2">TRL 2</option><option value="3">TRL 3</option><option value="4">TRL 4</option><option value="5">TRL 5</option><option value="6">TRL 6</option><option value="7">TRL 7</option><option value="8">TRL 8</option><option value="9">TRL 9</option>
                </select>
              </label>
              <label style={{display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>Targeted TRL
                <select value={v.trlTarget} onChange={v.onTrlTarget} style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "10px", padding: "0 10px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827", background: "#ffffff"}}>
                  <option value="1">TRL 1</option><option value="2">TRL 2</option><option value="3">TRL 3</option><option value="4">TRL 4</option><option value="5">TRL 5</option><option value="6">TRL 6</option><option value="7">TRL 7</option><option value="8">TRL 8</option><option value="9">TRL 9</option>
                </select>
              </label>
            </div>
          </div>
          <div style={{marginTop: "14px", display: "flex", gap: "4px"}} role="img" aria-label={v.trlSummary}>
            {(v.trlSteps || []).map((t, t_i) => (<React.Fragment key={t_i}>
              <div style={{flex: "1", minWidth: "0", display: "flex", flexDirection: "column", gap: "4px", alignItems: "stretch"}}>
                <div style={{height: "14px", borderRadius: "4px", background: t.color}}></div>
                <span style={{fontSize: "11px", textAlign: "center", color: "#4b5563", fontWeight: t.weight}}>{t.n}</span>
              </div>
            </React.Fragment>))}
          </div>
          <div style={{marginTop: "8px", display: "flex", flexWrap: "wrap", gap: "14px", fontSize: "12px", color: "#4b5563"}}>
            <span><span style={{display: "inline-block", width: "10px", height: "10px", borderRadius: "3px", background: "#9ca3af", verticalAlign: "middle"}}></span> Already reached</span>
            <span><span style={{display: "inline-block", width: "10px", height: "10px", borderRadius: "3px", background: "#7c3aed", verticalAlign: "middle"}}></span> This project</span>
            <span><span style={{display: "inline-block", width: "10px", height: "10px", borderRadius: "3px", background: "#ede9fe", verticalAlign: "middle"}}></span> After the project</span>
          </div>
        </div>

        <div style={{marginTop: "16px", border: "1px solid #e5e7eb", borderRadius: "18px", padding: "18px", display: "flex", flexWrap: "wrap", gap: "20px"}}>
          <div style={{flex: "1 1 320px", minWidth: "0"}}>
            <p style={{margin: "0", fontSize: "15px", fontWeight: "600"}}>1. Projects whose results you can use</p>
            <div style={{marginTop: "10px", display: "flex", flexDirection: "column", gap: "8px"}}>
              {(v.projects || []).map((pj, pj_i) => (<React.Fragment key={pj_i}>
                <div style={{display: "flex", gap: "10px", alignItems: "flex-start", background: "#f6f7f9", borderRadius: "12px", padding: "10px 12px"}}>
                  <span aria-hidden="true">📁</span>
                  <div style={{flex: "1", minWidth: "0"}}><p style={{margin: "0", fontSize: "14px", fontWeight: "600"}}>{pj.name}</p><p style={{margin: "2px 0 0", fontSize: "13px", lineHeight: "1.45", color: "#4b5563"}}>{pj.result}</p></div>
                  <button type="button" onClick={pj.remove} aria-label={`Remove ${pj.name}`} style={{flex: "none", minHeight: "32px", padding: "0 8px", background: "none", border: "none", font: "inherit", fontSize: "13px", color: "#b91c1c", cursor: "pointer"}}>Remove</button>
                </div>
              </React.Fragment>))}
            </div>
            <div style={{marginTop: "10px", display: "flex", flexDirection: "column", gap: "8px"}}>
              <label style={{display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>Project name
                <input type="text" value={v.newProjName} onChange={v.onNewProjName} placeholder="e.g. a Horizon 2020 or national project" style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "8px", padding: "0 10px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827"}} />
              </label>
              <label style={{display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>Results you can reuse
                <input type="text" value={v.newProjResult} onChange={v.onNewProjResult} placeholder="e.g. dataset, algorithm, prototype, pilot site" style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "8px", padding: "0 10px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827"}} />
              </label>
              <button type="button" onClick={v.addProject} style={{alignSelf: "flex-start", minHeight: "40px", padding: "0 16px", borderRadius: "10px", border: "1.5px dashed #7c3aed", background: "#faf5ff", font: "inherit", fontSize: "14px", fontWeight: "600", color: "#6d28d9", cursor: "pointer"}}>+ Add project</button>
            </div>
          </div>
          <div style={{flex: "1 1 320px", minWidth: "0", display: "flex", flexDirection: "column", gap: "12px"}}>
            <label style={{display: "flex", flexDirection: "column", gap: "6px", fontSize: "15px", fontWeight: "600", color: "#111827"}}>2. Publications (one per line, title or DOI)
              <textarea rows={4} value={v.pubs} onChange={v.onPubs} placeholder="e.g. Deep learning for short-term load forecasting, 2024" style={{border: "1px solid #d1d5db", borderRadius: "10px", padding: "10px 12px", font: "inherit", fontSize: "14px", fontWeight: "400", lineHeight: "1.5", color: "#111827", resize: "vertical"}}></textarea>
            </label>
            <label style={{display: "flex", flexDirection: "column", gap: "6px", fontSize: "15px", fontWeight: "600", color: "#111827"}}>3. Team expertise
              <textarea rows={2} value={v.extra} onChange={v.onExtra} placeholder="e.g. machine learning, smart grids, life-cycle assessment" style={{border: "1px solid #d1d5db", borderRadius: "10px", padding: "10px 12px", font: "inherit", fontSize: "14px", fontWeight: "400", lineHeight: "1.5", color: "#111827", resize: "vertical"}}></textarea>
            </label>
            <p style={{margin: "0", fontSize: "13px", color: "#4b5563"}}>Ideas are tailored to: <strong style={{color: "#111827"}}>{v.targetTitle}</strong></p>
            <button type="button" onClick={v.genIdeas} style={{alignSelf: "flex-start", display: "inline-flex", alignItems: "center", gap: "8px", minHeight: "46px", padding: "0 20px", borderRadius: "12px", border: "none", background: "#6d28d9", font: "inherit", fontSize: "15px", fontWeight: "600", color: "#ffffff", cursor: "pointer"}}>💡 Generate ideas</button>
          </div>
        </div>

        <div aria-live="polite">
          {v.ideasThinking && (<>
            <p role="status" style={{margin: "16px 0 0", fontSize: "15px", color: "#6d28d9"}}>🔬 {v.ideasStatus || "The agent is thinking…"}</p>
          </>)}
          {v.ideaNote && (<>
            <p style={{margin: "16px 0 0", fontSize: "13px", lineHeight: "1.5", color: "#92400e", background: "#fffbeb", borderRadius: "10px", padding: "8px 12px"}}>{v.ideaNote}</p>
          </>)}
        </div>
        <div style={{marginTop: "16px", display: "flex", flexWrap: "wrap", gap: "12px"}}>
          {(v.ideas || []).map((idea, idea_i) => (<React.Fragment key={idea_i}>
            <div style={{flex: "1 1 300px", border: "1px solid #e9d5ff", background: "#ffffff", borderRadius: "16px", padding: "16px", display: "flex", flexDirection: "column", gap: "8px"}}>
              <p style={{margin: "0", fontSize: "12px", fontWeight: "700", letterSpacing: "0.06em", textTransform: "uppercase", color: "#6d28d9"}}>Idea {idea.num}</p>
              <p style={{margin: "0", fontSize: "17px", fontWeight: "700", lineHeight: "1.3"}}>{idea.title}</p>
              <p style={{margin: "0", fontSize: "14px", lineHeight: "1.5", color: "#374151"}}>{idea.summary}</p>
              <p style={{margin: "0", fontSize: "13px", lineHeight: "1.5", color: "#374151"}}><strong>Builds on:</strong> {idea.buildsOn}</p>
              <p style={{margin: "0", fontSize: "13px", lineHeight: "1.5", color: "#374151"}}><strong>Beyond the state of the art:</strong> {idea.beyond}</p>
              <p style={{margin: "0", fontSize: "13px", lineHeight: "1.5", color: "#374151"}}><strong>Why it’s excellent:</strong> {idea.excellence}</p>
              {idea.citations && idea.citations.length > 0 && (<p style={{margin: "0", fontSize: "12px", lineHeight: "1.5", color: "#6b7280"}}><strong>State-of-the-art sources:</strong> {idea.citations.map((c, c_i) => (<React.Fragment key={c_i}>{c_i > 0 && " · "}{c}{idea.unverifiedCitations.includes(c) && (<span title="This paper was not found in OpenAlex: check it before you cite it." style={{marginLeft: "4px", fontWeight: "600", color: "#b45309"}}>⚠️ not found in OpenAlex</span>)}</React.Fragment>))}</p>)}
              <div>
                <p style={{margin: "0", fontSize: "13px", fontWeight: "700"}}>Possible publications</p>
                <ul style={{margin: "4px 0 0", paddingLeft: "18px", fontSize: "13px", lineHeight: "1.5", color: "#374151"}}>{(idea.pubList || []).map((pb, pb_i) => (<React.Fragment key={pb_i}><li>{pb.t}</li></React.Fragment>))}</ul>
              </div>
              <button type="button" onClick={idea.discuss} style={{marginTop: "auto", alignSelf: "flex-start", minHeight: "38px", padding: "0 14px", borderRadius: "10px", border: "1px solid #6d28d9", background: "#faf5ff", font: "inherit", fontSize: "14px", fontWeight: "600", color: "#6d28d9", cursor: "pointer"}}>💬 Discuss this idea</button>
            </div>
          </React.Fragment>))}
        </div>

        <div style={{marginTop: "24px", border: "1px solid #e5e7eb", borderRadius: "18px", padding: "18px"}}>
          <div style={{display: "flex", flexWrap: "wrap", gap: "12px", alignItems: "flex-end", justifyContent: "space-between"}}>
            <div style={{maxWidth: "640px"}}>
              <h3 style={{margin: "0", fontSize: "18px", fontWeight: "600"}}>The five key questions</h3>
              <p style={{margin: "4px 0 0", fontSize: "14px", lineHeight: "1.5", color: "#4b5563"}}>Optional for partners. Write your own answer, ask the Scientific Excellence Agent to answer, or both. Your answers also feed the agent.</p>
            </div>
            <button type="button" onClick={v.kqAskAll} style={{minHeight: "42px", padding: "0 16px", borderRadius: "12px", border: "none", background: "#6d28d9", font: "inherit", fontSize: "14px", fontWeight: "600", color: "#ffffff", cursor: "pointer"}}>⚛️🤖 Agent, answer all</button>
          </div>
          <div style={{marginTop: "14px", display: "flex", flexDirection: "column", gap: "14px"}}>
            {(v.kqs || []).map((q, q_i) => (<React.Fragment key={q_i}>
              <div style={{borderRadius: "14px", padding: "14px", background: "#fafafa", border: "1px solid #f1f2f4"}}>
                <div style={{display: "flex", flexWrap: "wrap", alignItems: "baseline", gap: "8px"}}>
                  <span style={{fontSize: "16px", fontWeight: "700"}}>{q.num}. {q.q}</span>
                  {q.killer && (<><span style={{fontSize: "11px", fontWeight: "700", letterSpacing: "0.04em", textTransform: "uppercase", padding: "3px 8px", borderRadius: "999px", background: "#fee2e2", color: "#b91c1c"}}>Killer question</span></>)}
                </div>
                <p style={{margin: "2px 0 0", fontSize: "13px", color: "#4b5563"}}>{q.hint}</p>
                <div style={{marginTop: "10px", display: "flex", flexWrap: "wrap", gap: "12px"}}>
                  <label style={{flex: "1 1 300px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>Partners’ answer (optional)
                    <textarea rows={3} value={q.value} onChange={q.onChange} placeholder="Write your answer…" style={{border: "1px solid #d1d5db", borderRadius: "10px", padding: "9px 12px", font: "inherit", fontSize: "14px", fontWeight: "400", lineHeight: "1.5", color: "#111827", background: "#ffffff", resize: "vertical"}}></textarea>
                  </label>
                  <div style={{flex: "1 1 300px", display: "flex", flexDirection: "column", gap: "6px"}}>
                    <span style={{fontSize: "13px", fontWeight: "600", color: "#6d28d9"}}>⚛️🤖 Agent’s answer</span>
                    {q.busy && (<><p style={{margin: "0", fontSize: "14px", color: "#6d28d9"}}>Thinking…</p></>)}
                    {q.hasAns && (<><p style={{margin: "0", fontSize: "14px", lineHeight: "1.55", color: "#1f2937", background: "#faf5ff", border: "1px solid #ede9fe", borderRadius: "10px", padding: "9px 12px", whiteSpace: "pre-wrap"}}>{q.ans}</p></>)}
                    <button type="button" onClick={q.ask} style={{alignSelf: "flex-start", minHeight: "36px", padding: "0 12px", borderRadius: "10px", border: "1px solid #6d28d9", background: "#ffffff", font: "inherit", fontSize: "13px", fontWeight: "600", color: "#6d28d9", cursor: "pointer"}}>{q.askLabel}</button>
                  </div>
                </div>
              </div>
            </React.Fragment>))}
          </div>
          {v.kqNote && (<><p style={{margin: "12px 0 0", fontSize: "13px", lineHeight: "1.5", color: "#92400e", background: "#fffbeb", borderRadius: "10px", padding: "8px 12px"}}>{v.kqNote}</p></>)}
        </div>

        <div id="sea-chat" style={{marginTop: "20px", border: "1px solid #e5e7eb", borderRadius: "18px", overflow: "hidden"}}>
          <div style={{padding: "14px 16px", background: "#faf5ff", borderBottom: "1px solid #ede9fe"}}>
            <p style={{margin: "0", fontSize: "15px", fontWeight: "600"}}>💬 Discuss with the Scientific Excellence Agent</p>
            <p style={{margin: "2px 0 0", fontSize: "13px", color: "#4b5563"}}>{v.chatContext}</p>
            <p style={{margin: "6px 0 0", fontSize: "12px", lineHeight: "1.45", color: "#6d28d9", background: "#ffffff", border: "1px solid #ede9fe", borderRadius: "8px", padding: "5px 8px"}}>🧠 {v.seaKnows}</p>
          </div>
          <div style={{padding: "16px", display: "flex", flexDirection: "column", gap: "10px", maxHeight: "420px", overflowY: "auto"}} aria-live="polite">
            {v.chatEmpty && (<>
              <p style={{margin: "0", fontSize: "14px", color: "#6b7280"}}>Ask anything, for example: “How can we make the objectives more ambitious?” or “Which methodology would convince evaluators?”</p>
            </>)}
            {(v.chat || []).map((m, m_i) => (<React.Fragment key={m_i}>
              {m.isUser && (<><div style={{alignSelf: "flex-end", maxWidth: "80%", background: "#0b62e8", color: "#ffffff", borderRadius: "14px 14px 4px 14px", padding: "10px 12px", fontSize: "14px", lineHeight: "1.5", whiteSpace: "pre-wrap"}}>{m.text}</div></>)}
              {m.isAgent && (<><div style={{alignSelf: "flex-start", maxWidth: "85%", background: "#f3f4f6", color: "#111827", borderRadius: "14px 14px 14px 4px", padding: "10px 12px", fontSize: "14px", lineHeight: "1.5", whiteSpace: "pre-wrap"}}><span aria-hidden="true">🔬 </span>{m.text}</div></>)}
            </React.Fragment>))}
          </div>
          <div style={{padding: "12px", borderTop: "1px solid #f1f2f4", display: "flex", gap: "8px", alignItems: "flex-end"}}>
            <label style={{flex: "1", minWidth: "0"}}><span style={{position: "absolute", width: "1px", height: "1px", overflow: "hidden", clip: "rect(0 0 0 0)"}}>Message to the agent</span>
              <textarea rows={2} value={v.chatDraft} onChange={v.onChatDraft} placeholder="Write your question or idea… the agent always knows what you fed it" style={{width: "100%", boxSizing: "border-box", border: "1px solid #d1d5db", borderRadius: "10px", padding: "10px 12px", font: "inherit", fontSize: "14px", lineHeight: "1.5", color: "#111827", resize: "vertical"}}></textarea>
            </label>
            <button type="button" onClick={v.sendChat} style={{flex: "none", minHeight: "46px", padding: "0 18px", borderRadius: "12px", border: "none", background: "#6d28d9", font: "inherit", fontSize: "15px", fontWeight: "600", color: "#ffffff", cursor: "pointer"}}>Send</button>
          </div>
        </div>
    </>
  );
}
