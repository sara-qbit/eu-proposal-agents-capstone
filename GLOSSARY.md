# EU Proposal Funding Agents Supporters

A consortium prepares an EU funding proposal for a real call; specialised agents help it search,
check eligibility, plan and draft.

## Language

**New Proposed Project**:
The EU project the consortium is preparing a proposal for.
_Avoid_: Project (alone), proposal idea

**Funded Project**:
A past project the user feeds in (any funder) whose results the New Proposed Project builds on.
_Avoid_: Past project, previous project

**CORDIS Project**:
An EU-funded project found by an agent in CORDIS; the state of the art to go beyond and a source of partner suggestions.
_Avoid_: EU project, award

**Workspace**:
All shared data for one New Proposed Project: call, consortium, idea, TRL, fed knowledge, planning and chats.
_Avoid_: Project, session, shared state

**Account**:
A user who signs in with email and password. Workspaces belong to their members, never to whoever holds an ID or link.
_Avoid_: Profile (that is the Startup Profile), login (as a noun)

**Startup Profile**:
What a startup tells the app about itself on the EU Funding for Startups page: expertise, domain keywords, country,
team size, founding year, optional TRL, possible roles, past grants, available time, and optionally turnover and
balance-sheet total (for the EU SME definition). One per Account, saved apart from Workspaces; only its owner sees it.
_Avoid_: Company profile, organisation (that is a partner in a Workspace)

**Eligibility at a glance**:
The startup's status from pure rules: the EU SME definition, its Horizon Europe funding rate per action type
(a for-profit company), whether its country is a Member State, an Associated Country or a Widening country, and the first step (register a PIC).
_Avoid_: Eligibility check (that is the consortium check on the Eligibility page)

**Session** (sign-in session):
The signed-in state of one browser: an httpOnly cookie, ended by sign-out or after 14 days. Only this meaning; a Workspace is never a session.
_Avoid_: Token (in the UI)

**Membership**:
An Account's place in one Workspace, with a role: owner, editor or viewer. The creator is the owner.
_Avoid_: Access, permission (for the stored link)

**Role**:
What a member may do in one Workspace. A viewer reads; an editor also changes the Workspace and runs
Actions; an owner also manages members and share links. A Workspace always keeps at least one owner.
_Avoid_: Permission level, admin

**Share token**:
The random secret in a share link (`/join#<token>`; the UI says "share link") that adds whoever opens it, signed in, to one
Workspace with one role (viewer or editor) until it expires (1, 7 or 30 days) or an owner revokes it.
Shown once; only its hash is stored. Joining raises a member's role to the link's, never lowers it.
_Avoid_: Invite, Workspace link (the old `?ws=` bearer link)

**Pager-Proposal**:
The short first proposal in 8 parts, from the call topic to costs and duration.
_Avoid_: One-pager, One Page Proposal (in the UI)

**Four Page Proposal**:
Four parts of about one page each: Abstract, B1 Excellence, B2 Impact and B3 Implementation.
_Avoid_: 4-pager, short proposal

**Expected Outcome**:
A result the call says funded projects must contribute to, quoted from the call text.
_Avoid_: Objective, goal

**Scope item**:
One distinct point of what the call says proposals should do, numbered S1, S2… in the Call brief.
_Avoid_: Requirement, task

**Call brief**:
What the selected call asks for, read once from its text: numbered Expected Outcomes and Scope items,
required activities, the projects and initiatives it names, and the regulations it names.
_Avoid_: Call summary, call profile

**Project list**:
Everything the consortium must take into account for one call: its Funded Projects, related CORDIS
Projects, other projects or initiatives, and regulations or acts such as the AI Act.
_Avoid_: References, bibliography

**Lead User**:
An organisation or group that will take up and use the New Proposed Project's results.
_Avoid_: Customer, stakeholder (alone)

**Action**:
One user-triggered run of an agent graph, such as "Search", "Generate ideas" or "Generate Pager".
_Avoid_: Job, task, request

**PM Organisation**:
An organisation that coordinates or manages EU projects in a field, found as the coordinator of matching
CORDIS Projects and suggested to a startup as a consortium to contact (with the "suggestions only, not
affiliated" disclaimer). Ranked by the number of matching CORDIS Projects it coordinated, then the most recent.
_Avoid_: Project manager (a person), lead partner

**Budget justification**:
The Project Manager agent's text for the "resources" part of a proposal: for each main cost item of the
🧾 Financial Administration/Budget, what it pays for and in which work package.
_Avoid_: Budget narrative, cost explanation
