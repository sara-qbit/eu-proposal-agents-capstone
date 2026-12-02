"use client";

// The two agent chats of the planning page (⚛️🤖 Scientific Excellence, 🧭🤖 Project Manager).
// Short-term memory lives in the backend; the history is reloaded after every answer.
// The chat boxes' drafts live here so a half-typed message survives a tab switch.

import { useState } from "react";
import { api } from "@/lib/api";
import { ERROR_KEYS } from "@/lib/errorKeys";
import { useReportedLoad } from "@/lib/useReportedLoad";
import type { useAgent } from "@/lib/useAgent";
import type { Msg } from "./model";

export type ChatBox = "sea" | "pm" | "chat" | "impact";
type Agent = ReturnType<typeof useAgent>;
type Lists = { sea: Msg[]; pm: Msg[] };

export function useChats(wsId: string | undefined, target: string | undefined, agent: Agent) {
  const [drafts, setDrafts] = useState<Record<ChatBox, string>>({ sea: "", pm: "", chat: "", impact: "" });  // prettier-ignore
  const { data, setData, retry: reload } = useReportedLoad<Lists>(
    ERROR_KEYS.chats,
    "The chat history could not be loaded",
    async () => {
      const [sea, pm] = await Promise.all([
        api<Msg[]>(`/api/workspaces/${wsId}/chat/sea`),
        api<Msg[]>(`/api/workspaces/${wsId}/chat/pm`),
      ]);
      return { sea, pm };
    },
    [wsId, target],
    { enabled: !!wsId },
  );
  const seaChat = data?.sea ?? [];
  const pmChat = data?.pm ?? [];
  const edit = (who: "sea" | "pm", change: (l: Msg[]) => Msg[]) =>
    setData((d) => {
      const cur = d ?? { sea: [], pm: [] };
      return { ...cur, [who]: change(cur[who]) };
    });

  /** Adds an agent line to the Scientific Excellence chat (e.g. "📥 Fed: project …"). */
  const sayInSea = (text: string) => edit("sea", (l) => [...l, { role: "agent", text }]);

  const setDraft = (box: ChatBox, text: string) => setDrafts((d) => ({ ...d, [box]: text }));

  /** Sends the draft of `box`; the Scientific Excellence chat also names the focused idea. */
  const send = (who: "sea" | "pm", box: ChatBox, focusTitle: string) => {
    const text = drafts[box].trim();
    if (!text || agent.busy) return;
    const setList = (change: (l: Msg[]) => Msg[]) => edit(who, change);
    setDraft(box, "");
    setList((l) => [...l, { role: "user", text }, { role: "agent", text: "…" }]);
    let streamed = "";
    agent.run(
      who === "sea" ? "chat_sea" : "chat_pm",
      { message: text, focus: who === "sea" ? focusTitle : "" },
      {
        onToken: (t) => {
          streamed += t;
          setList((l) => [...l.slice(0, -1), { role: "agent", text: streamed }]);
        },
        onMessage: (t) => setList((l) => [...l.slice(0, -1), { role: "agent", text: t || streamed }]),
        onNotice: (t) => {
          streamed = ""; // the broken answer is dropped; the fallback model answers from the start
          setList((l) => [...l.slice(0, -1), { role: "notice", text: t }, { role: "agent", text: "…" }]);
        },
        onResult: () => reload(),
        onError: (msg) => setList((l) => [...l.slice(0, -1), { role: "agent", text: msg }]),
      },
    );
  };

  return { seaChat, pmChat, drafts, setDraft, send, sayInSea };
}

/** A chat history as the mockup's message list expects it. */
export function chatList(list: Msg[]) {
  return list.map((m) => ({
    text: m.role === "notice" ? `⚠️ ${m.text}` : m.text,
    isUser: m.role === "user",
    isAgent: m.role !== "user",
  }));
}
