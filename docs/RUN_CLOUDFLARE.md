# Run — Cloudflare Workers AI (free)

**English** | [한국어](RUN_CLOUDFLARE.ko.md)

## Data terms (prompt training / retention)

- **Training**: Cloudflare does **not** use Customer Content processed by
  Workers AI to train AI models.
- **Retention**: standard inference is not retained after the response
  (stateful features and safety/security/legal exceptions aside).
- **Limits**: **10,000 Neurons per day** free allocation, shared across all
  models, resetting at 00:00 UTC. Hard stop after the daily allocation.
  Some newer models need the Workers Paid plan.

## OpenCode data conditions

OpenCode's built-in providers follow a **zero-retention policy and do not use
your data for model training**, with exceptions. Free models in particular:

- **Zero retention + no training**: DeepSeek V4.1 Flash 1214 Free,
  Hy4.1 flash Free.
- **No training, 30-day retention**: Muse Ember 1.1 Free.
- **May be retained/used to improve the model**: Crux-Alpha Free, Big Pickle,
  Tidepool Alpha Free, Iceman Free, Flint 1.1 Free.
- **Trial use only** (do not submit personal/confidential data):
  Nemotron 3.5 Lightning / Super VL Free.
- Free-tier chat models require OpenCode; all are **limited time** and may
  become paid or be removed. See `docs/console/models` in the OpenCode docs.

## 1. Get the key

1. Sign in at <https://dash.cloudflare.com/> (free account).
2. Note your **account ID** — it is the 32-character hex segment in the
   dashboard URL: `https://dash.cloudflare.com/<ACCOUNT_ID>/...`.
3. Create an API token with **Workers AI** permission and save it (one line,
   no quotes) to:

```
~/.config/opencode/cloudflare.key
```

A Workers AI-only token cannot read the account list via API, so the
account ID must come from the dashboard URL.

## 2. Connect

The provider is registered with `baseURL`
`https://api.cloudflare.com/client/v4/accounts/<ACCOUNT_ID>/ai/v1` and the
key via `{file:~/.config/opencode/cloudflare.key}`. Register only models
confirmed working on the free allocation, e.g.
`@cf/openai/gpt-oss-120b` and `@cf/meta/llama-3.3-70b-instruct-fp8-fast`.
Paid models in the catalog return **402** on the free plan.

## 3. Verify / probe

```powershell
$key = Get-Content "$env:USERPROFILE\.config\opencode\cloudflare.key" -Raw
$acct = "<ACCOUNT_ID>"
curl.exe -s -m 30 "https://api.cloudflare.com/client/v4/accounts/$acct/ai/models?per_page=100" -H "Authorization: Bearer $($key.Trim())"
```

A chat probe on a free model (`@cf/openai/gpt-oss-120b`) should return
HTTP 200. A 402 means the model is not on the free allocation.

## 4. Use in OpenCode

Select a free-allocation model such as `@cf/openai/gpt-oss-120b`. The
Neurons budget is shared across all Workers AI models, so a heavy day on
one model eats into the others.

## 5. Quota

10,000 Neurons/day (00:00 UTC reset). On a 4006 "daily free allocation used
up" error, wait for the reset or switch to another provider in your chain.
