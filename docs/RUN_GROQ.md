# Run — Groq (free)

**English** | [한국어](RUN_GROQ.ko.md)

## Data terms (prompt training / retention)

- **Training**: by default Groq **does not retain prompts/outputs and does
  not train on them**, on any tier. Zero Data Retention is available to all
  customers.
- **Retention**: no permanent retention; troubleshooting / suspected-abuse
  logs may be kept up to 30 days.
- **Use**: free plan is for building and testing; no credit card required.
- **Limits** (per model, Free Plan): **10 RPM / 100 RPD** for
  `openai/gpt-oss-120b`, `openai/gpt-oss-20b`, `qwen/qwen3.8-27b`;
  8,000 TPM / 200,000 TPD. `openai/gpt-oss-safeguard-20b` is 3 RPM / 2,000
  TPM and `allam-2-7b` is 6,000 TPM / 100 RPD. The `docs/models` price list
  is the paid Developer Plan — the Free Plan uses the same endpoints within
  its free limits (ping-verified HTTP 200). Check the official rate-limits
  page — figures change.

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

1. Open <https://console.groq.com/keys> and sign up. **Google or GitHub
   login is more reliable than email** — email verification is the most
   common `signup_blocked` cause.
2. Create an API key (`gsk_...`) and save it (one line, no quotes) to:

```
~/.config/opencode/groq.key
```

If you see `Code: signup_blocked`, do not retry in a loop: use Google/GitHub
login in a normal browser, wait a few hours, and include the `Ref` code when
contacting support. VPN/proxy and repeated attempts make it worse.

## 2. Connect

The provider is registered with `baseURL` `https://api.groq.com/openai/v1`
and the key via `{file:~/.config/opencode/groq.key}`. Models confirmed in
the free catalog: `openai/gpt-oss-120b`, `openai/gpt-oss-20b`,
`qwen/qwen3.8-27b`, `allam-2-7b`, `openai/gpt-oss-safeguard-20b`.

## 3. Verify / probe

```powershell
$key = Get-Content "$env:USERPROFILE\.config\opencode\groq.key" -Raw
curl.exe -s -m 30 "https://api.groq.com/openai/v1/models" -H "Authorization: Bearer $($key.Trim())"
```

A chat probe with `max_tokens` 60 should return HTTP 200 in well under a
second (Groq's LPU inference is the fastest of the free tiers).

## 4. Use in OpenCode

Select a model such as `groq/openai/gpt-oss-120b`. Best as a fast burst
worker; daily request caps are small, so keep it off the critical path.

## 5. Quota

Per-model RPM/RPD/TPM/TPD on the free plan. On 429, wait for the window and
retry once. Groq's free tier is often cut without much notice — re-check
`console.groq.com/docs/rate-limits` after a 429 storm.
