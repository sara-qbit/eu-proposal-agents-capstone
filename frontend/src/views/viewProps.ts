// Ticket 21: the shared view props. The views were converted from the mockup (texts word for
// word) and took `v: any` under @ts-nocheck; each now declares the values it reads as a type
// built from these pieces, so tsc checks every page against its view.

import type { ChangeEvent, MouseEvent, ReactNode } from "react";

export type { CallOption } from "@/lib/api";

/** What every converted view takes: one object of values and handlers, `v`. */
export type ViewProps<V> = { v: V };

/** A change handler of a form field. */
export type OnChange<T extends HTMLElement = HTMLInputElement> = (e: ChangeEvent<T>) => void;
/** A click handler; links pass their event so the default navigation can be stopped. */
export type OnClick = (e?: MouseEvent) => void;
/** A keyboard handler of a field. */
export type OnKey = (e: React.KeyboardEvent<HTMLInputElement>) => void;
/** A rendered part a page passes into its view (a panel, a dialog). */
export type Slot = ReactNode;

// --- the Pager-Proposal and Four Page Proposal views share their values ------------------------

export type DraftSection = { heading: string; bySea: boolean; byPm: boolean; byAuto: boolean; paras: { t: string }[] };  // prettier-ignore
/** The values both draft pages show. */
export type DraftCommon = {
  target: string;
  callOptions: import("@/lib/api").CallOption[];
  onTarget: OnChange<HTMLSelectElement>;
  callName: string;
  docInputs: string;
  busyText: string;
  review: Slot;
  statusLabel: string;
};
/** One draft's own values; each page names them after its kind (pagerGen, fourGen...). */
export type DraftOwn = {
  gen: () => void;
  busy: boolean;
  note: string;
  has: boolean;
  stale: boolean;
  title: string;
  for: string;
  sections: DraftSection[];
};
export type DraftVals<P extends string> = DraftCommon & {
  [K in keyof DraftOwn as `${P}${Capitalize<K>}`]: DraftOwn[K];
};

/** A chat message of the agents' chats (Scientific Excellence, Project Manager). */
export type ChatMsg = { text: string; isUser: boolean; isAgent: boolean };
