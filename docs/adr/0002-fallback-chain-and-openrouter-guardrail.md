# Fallback chain of cheap models, limited by the OpenRouter key's guardrail

gpt-6-luna is the default and always answers first, through its cheapest OpenRouter provider. When
the chosen model is not found or its providers fail (also in the middle of a streamed answer), the
next model answers from the start: gpt-6-luna → Gemini 2.5 Flash Lite → Claude Haiku 5.5. Passing
errors (timeouts, 429, 500) are first retried on the same model. A fallback model whose answer does
not fit the required structure passes on to the next one; gpt-6-luna's does not. A model that failed
is not asked again in the same request. The user sees which model answered ("gpt-6-luna is
unavailable, so Gemini 2.5 Flash Lite answers instead."), and costs are logged under that model.

The safety check (off-topic and prompt-injection guard) never falls back: a smaller model must not
judge injection attempts. When gpt-6-luna is down, chat answers without tools and idea assessment is
refused.

Costs are what OpenRouter reports for each call (`usage.cost`, also kept from the last piece of a
streamed answer); the configured prices are used only when it reports none. A background check
compares every configured model ID and price with OpenRouter's model lists at startup and then once a
day, and reports problems in `GET /api/health` without stopping the app.

## Why

One unavailable model must not break every agent, and the fallbacks must stay cheap. The OpenRouter
key belongs to Turing's organisation and has a $32 limit; its guardrail (workspace "default") allows
only some models. A live scan of the 60 cheapest models with tool calls and structured output
(2026-12-02) found which pass; the chain uses the cheapest non-Chinese ones that answered correctly.
The model selector offers only models that work with the key: gpt-6-luna and Gemini 3.5 Flash Lite.

## Considered options

- Solar Mini 4.5 and Mistral Nemo (the cheapest overall): blocked by the guardrail.
- Opus 5.5 and Llama 4 Scout in the selector: blocked by the guardrail; removed.
- DeepSeek models (allowed and cheap): rejected by the user, Chinese provider.
- GPT-5 Nano (allowed, cheap): rejected, too slow (11 s for a short structured answer).
- Removing or loosening the guardrail: rejected, it protects proposal data and the shared budget.
- Asking OpenRouter for each streamed answer's cost afterwards: rejected, an extra request per answer;
  the cost already arrives in the stream.

## Consequences and lessons

- The guardrail is Turing's and can change. A model it blocks later is skipped with a short delay;
  the daily check does not see guardrail blocks, only missing models and price changes.
- `provider.require_parameters` is set only where some providers lack tools or structured output
  (Claude Haiku 5.5): on gpt-6-luna it left no endpoint at all (404), which broke the default model for
  two commits until a live check found it.
- Unit tests use fake models and cannot see routing or guardrail problems. Every model choice is
  checked live against the real key before it is committed.
