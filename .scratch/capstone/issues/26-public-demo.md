# 26: Public demo

**Spec:** `.scratch/capstone/spec.md`

**What to build:** Frontend on Vercel, backend on Render, PostgreSQL + pgvector on Neon. The user creates the accounts (guided step by step); secrets set in each platform; release = merge to main, automatic deploy, health check; OpenRouter key with a spending cap; registration needs the invite code.

**Blocked by:** 25: Docker Compose

**Status:** done (2026-12-10)

- [x] The public URL works behind the login (https://eu-proposal-agents-capstone.vercel.app: signed out 401, register refused without the invite code, `Secure` session cookie)
- [x] A failed health check is visible; a redeploy from main works (Render `healthCheckPath: /api/health`: a failed check marks the deploy failed in Render's Events and on the GitHub deployment, the old version keeps running; a push to `main` redeploys Render and Vercel)
- [x] Spending cap set (OpenRouter key `eu-demo` with its own credit limit)
