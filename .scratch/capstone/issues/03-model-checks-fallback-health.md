# 03: Model checks at startup, fallback model, health endpoint

**Spec:** `.scratch/capstone/spec.md`

**What to build:** At startup the app checks every configured OpenRouter model ID and price against the (cached) model list and reports problems. A configured fallback model answers when the chosen model fails with model-not-found or provider errors, and the response says which model answered. The health endpoint reports database, LLM provider and model-check status.

**Blocked by:** None (can start immediately)

**Status:** done (tests in `backend/tests/test_model_checks.py` and `test_search_and_rules.py`)

- [x] Test: a wrong model ID in the configuration is reported by health, and the app still starts
- [x] Test: chosen model fails -> fallback answers, and the response names the fallback model
- [x] Test: health shows database, provider and models status
- [x] The UI shows a notice when the fallback model answered
