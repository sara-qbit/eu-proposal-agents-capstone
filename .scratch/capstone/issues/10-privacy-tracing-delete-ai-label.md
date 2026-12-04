# 10: Privacy: tracing opt-in with redaction, delete Workspace, AI label

**Spec:** `.scratch/capstone/spec.md`

**What to build:** A Workspace setting "Share traces with LangSmith", off by default, changed by the owner. When on, proposal texts, idea, consortium and partner data and budget figures are redacted in trace inputs and outputs; model, tokens, cost, latency and tool names remain. The owner can delete a Workspace and all its data. Generated drafts carry an "AI-generated draft, check before submitting" label.

**Blocked by:** 08: Roles and members

**Status:** done

- [x] Test: tracing off -> no trace is sent for that Workspace's runs
- [x] Test (pure function): redaction replaces the listed fields and keeps the metadata
- [x] Test: delete removes the Workspace, memberships, share tokens and its knowledge documents
- [x] The AI label shows on Pager-Proposal and Four Page Proposal drafts
- [x] Playwright: owner turns tracing on, an editor cannot, owner deletes the Workspace (v10); the Pager label is checked in the live v03 journey
