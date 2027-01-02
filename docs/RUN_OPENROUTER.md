# Run — OpenRouter (free models)

**English** | [한국어](RUN_OPENROUTER.ko.md)

## Data terms (prompt training / retention)

- **Training**: depends on the **underlying model provider**. OpenRouter
  itself keeps prompts/responses only to prevent abuse (not for training),
  but **some providers retain and may train on your data**. Free models in
  particular: decide the free-model settings deliberately — they do **not**
  inherit the policy you chose for paid models.
- **Retention**: with **ZDR (Zero Data Retention)** on, prompts are kept
  only for abuse detection/investigation. Without it, retention and
  training follow the provider's own policy.
- **Limits**: free (`:free`) models — **20 RPM / 50 RPD** on accounts that
  have bought less than $10 of credits; **1,000 RPD** after $10+ of lifetime
  purchases. Daily reset at 00:00 UTC. `openrouter/free` is a router that
  picks a free model for you.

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

1. Sign up at <https://openrouter.ai/keys> and create an API key
   (`sk-or-v1-...`).
2. Save it (one line, no quotes) to:

```
~/.config/opencode/openrouter.key
```

## 2. Connect

The provider is registered with `baseURL` `https://openrouter.ai/api/v1` and
the key via `{file:~/.config/opencode/openrouter.key}`. Register only
`:free` models confirmed in your `/v1/models` list, e.g. `openrouter/free`,
`google/gemma-4-31b-it:free`, `google/gemma-4-26b-a4b-it:free`,
`nvidia/nemotron-3.5-lightning:free`, `z-ai/glm-5.3:free`,
`recursive/flint-v1.1:free`, `prime-intellect/intellect-4:free`.

## 3. Verify / probe

```powershell
$key = Get-Content "$env:USERPROFILE\.config\opencode\openrouter.key" -Raw
curl.exe -s -m 30 "https://openrouter.ai/api/v1/auth/key" -H "Authorization: Bearer $($key.Trim())"
curl.exe -s -m 30 "https://openrouter.ai/api/v1/models" -H "Authorization: Bearer $($key.Trim())"
```

A chat probe on `openrouter/free` should return HTTP 200 and name the
model actually used in the response.

## 4. Use in OpenCode

Select a `:free` model or `openrouter/free`. Turn on **ZDR** in OpenRouter
settings if your prompts may be sensitive — free models without ZDR may
retain and train on them.

## 5. Quota

20 RPM / 50 RPD for `:free` models (1,000 RPD after $10+ of lifetime
purchases). On 429, wait for the daily reset (00:00 UTC) or fall through to
the next model in your chain. The free-model roster changes often — re-probe
`/v1/models` when a model 404s.
