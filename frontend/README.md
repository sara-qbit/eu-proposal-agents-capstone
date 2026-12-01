# Frontend (Next.js)

The web app of **EU Proposal Funding Agents Supporters**. See the [main README](../README.md) for
what it does, how to configure the backend and how to run everything.

```bash
npm install
npm run dev          # http://localhost:3000 (backend on http://127.0.0.1:8000)
npx playwright test  # end-to-end tests against the running app
```

- `src/views/`: the mockup's pages converted to JSX word for word by `scripts/mockup_to_jsx.py`,
  then adapted (dynamic call lists, agent status, review panels).
- `src/app/<page>/page.tsx`: each page computes the values its view needs (the port of the mockup's
  `renderVals()`) from the backend API.
- `src/lib/`: API client, Server-Sent Events for agent Actions, the shared Workspace context.
- `src/components/`: header, model selector, consent dialog, Evaluator review panel, Impact and work
  plan panels, memory panel, usage badge.
