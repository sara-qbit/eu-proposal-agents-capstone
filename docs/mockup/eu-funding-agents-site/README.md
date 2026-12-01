# EU Proposal Funding Agents Supporters (mockup)

A clickable mockup of the website, exported from the Claude design canvas.

## Pages

| File | What it is |
|---|---|
| `index.html` | Overview page (Horizon Europe banner, robot logo, menu) |
| `app.html` | Search Horizon Projects, Eligibility Criteria, Planning & Preparation (7 sub-items), Pager-Proposal and Four Page Proposal. One file, because these pages share data (partners, selected call, TRL, ideas). Open a page directly with `app.html#search`, `#elig`, `#plan`, `#pager` or `#four`. |
| `full-proposal.html` | Full-Proposal ("coming soon") |
| `design-source/` | The original design files from the canvas, kept for reference |

## Run it

Open `index.html` in a browser, or run a small local server in this folder:

```
npx serve .
```

## Notes

- All calls, scopes and rules are **examples**. Partners are shown only as Partner 1, 2, ... with their country.
- The agents (Scientific Excellence Agent, Project Manager Agent) work in **preview mode**: they answer with templates built from the user's inputs. To make them answer live, connect them to the Python backend (FastAPI + LangGraph) (never put an API key in the browser).
- `app.html` uses a small built-in renderer: the HTML inside `<template id="dc-tpl">` uses `{{ holes }}`, `<sc-for>` loops and `<sc-if>` conditions, and all logic lives in the `Component` class (`renderVals()`).

## Suggested first prompt for Claude Code

> Read README.md, index.html, app.html and full-proposal.html. This is a clickable mockup of my website "EU Proposal Funding Agents Supporters". Rebuild it as a proper **Next.js** project, keeping the same design, texts, pages, sub-items and behaviour. Split app.html into pages and components with shared state. The agents run in a Python backend (FastAPI + LangGraph) that the Next.js frontend calls; the default model is gpt-luna-6 (see CLAUDE.md and SPEC.md). Start by proposing a folder structure and a plan, then wait for my OK.
