# Run — NVIDIA NIM (free developer)

**English** | [한국어](RUN_NVIDIA.ko.md)

## Data terms (prompt training / retention)

- **Training**: some sources report NVIDIA may use free-endpoint content to
  improve products; treat it as *trainable*. Paid/enterprise NIM terms are
  stricter.
- **Retention**: not stored or used after each session ends, except for some
  cases (e.g. fine-tuning data, security logs).
- **Use**: free developer access is **prototyping / testing only** (API Trial
  Terms). Production use needs a paid plan.
- **Limits**: free Developer Program members get about **40 RPM / 10,000
  requests per day** (varies by model and traffic).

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

1. Join the free NVIDIA Developer Program at <https://build.nvidia.com/>.
2. Open <https://build.nvidia.com/settings/api-keys> and create a key
   (`nvapi-...`).
3. Save it (one line, no quotes) to:

```
~/.config/opencode/nvidia.key
```

## 2. Connect

The provider is registered with `baseURL`
`https://integrate.api.nvidia.com/v1` and the key via
`{file:~/.config/opencode/nvidia.key}`. Update `opencode.json` (back up
first) with models confirmed in your account's `/v1/models` list, e.g.
`nvidia/nemotron-3.5-lightning-30b-a3b`, `qwen/qwen4-35b-a3b`,
`nvidia/nemotron-3.5-super-vl-120b-a12b`, `z-ai/glm-5.3-flash`.

## 3. Verify / probe

```powershell
$key = Get-Content "$env:USERPROFILE\.config\opencode\nvidia.key" -Raw
curl.exe -s -m 30 "https://integrate.api.nvidia.com/v1/models" -H "Authorization: Bearer $($key.Trim())"
```

A chat probe with `max_tokens` 60 should return HTTP 200. Thinking models
return the answer in `reasoning_content`.

## 4. Use in OpenCode

Select a model such as `nvidia/nemotron-3.5-lightning-30b-a3b`. Use it for
prototyping and evaluation only; move production workloads to a paid plan.

## 5. Quota

About 40 RPM / 10,000 requests per day for free members (model-dependent).
On 429, wait and retry once; do not burst. Free-endpoint models rotate in and
out of the catalog, so re-probe `/v1/models` when a model 404s.
