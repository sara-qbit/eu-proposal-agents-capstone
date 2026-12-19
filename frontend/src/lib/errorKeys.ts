// Every error key the toast list knows (ticket 06). One reporter per key: a key shared by two
// components would let one component clear the other's error.

export const ERROR_KEYS = {
  autosave: "autosave",
  storage: "storage",
  agentData: "agent-data",
  savedModel: "saved-model",
  models: "models",
  usage: "usage",
  search: "search",
  eligibility: "eligibility",
  call: "call",
  planner: "planner",
  chats: "chats",
  refresh: "refresh",
  memories: "memories",
  forget: "forget",
  projectList: "project-list",
  projectListEdit: "project-list-edit",
  callBrief: "call-brief",
  impactOutcomes: "impact-outcomes",
  draftInputs: "draft-inputs",
  draftRefresh: "draft-refresh",
  workspaces: "workspaces",
  signOut: "sign-out",
  members: "members",
  membersEdit: "members-edit",
  shareLinks: "share-links",
  shareLinksEdit: "share-links-edit",
  shareOptions: "share-options",
  join: "join",
  role: "role",
  privacy: "privacy",
  privacyEdit: "privacy-edit",
  deleteWorkspace: "delete-workspace",
  savedCalls: "saved-calls",
  saveCall: "save-call",
  startupCountries: "startup-countries",
  startupProfile: "startup-profile",
  startupProfileSave: "startup-profile-save",
  startupMatches: "startup-matches",
  startupOutreach: "startup-outreach",
  startupCopy: "startup-copy",
  startupShortlist: "startup-shortlist",
  startupWorkspace: "startup-workspace",
} as const;

export type ErrorKey =
  | (typeof ERROR_KEYS)[keyof typeof ERROR_KEYS]
  | `action:${string}`
  | `decide:${string}`;

/** The error of one agent Action (its Retry runs the Action again). */
export const actionKey = (action: string): ErrorKey => `action:${action}`;
/** The error of a decision on a reviewed draft. */
export const decideKey = (kind: string): ErrorKey => `decide:${kind}`;
