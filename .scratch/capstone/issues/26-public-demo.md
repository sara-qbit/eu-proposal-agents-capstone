# 26: Public demo

**Spec:** `.scratch/capstone/spec.md`

**What to build:** Frontend on Vercel, backend on Render, PostgreSQL + pgvector on Neon. The user creates the accounts (guided step by step); secrets set in each platform; release = merge to main, automatic deploy, health check; OpenRouter key with a spending cap; registration needs the invite code.

**Blocked by:** 25: Docker Compose

**Status:** ready-for-human

- [ ] The public URL works behind the login
- [ ] A failed health check is visible; a redeploy from main works
- [ ] Spending cap set
