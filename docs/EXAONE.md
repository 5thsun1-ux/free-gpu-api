# EXAONE (free) — OpenCode provider

**English** | [한국어](EXAONE.ko.md)

LG's EXAONE free API through the OpenAI-compatible endpoint.

## Endpoint

| | |
|---|---|
| Base URL | `https://api.exaone.ai/v1` |
| Model | `k-exaone_v2.5` (the only model offered) |
| Key | `~/.config/opencode/exaone.key` |
| Auth | `Authorization: Bearer <key>` |

## Install

1. Get a key from the EXAONE docs / console:
   <https://docs.exaone.ai/ko/docs/overview>.
2. Save it to `~/.config/opencode/exaone.key`.
3. GUI: `tools/api_buttons.py` → 2 · 엑사원 → **연결 테스트** → **저장**.

## Current status (honest)

The key stored in `~/.config/opencode/exaone.key` returns **HTTP 401
`invalid api key`** as of 2026-12-27. A fresh key is required — the
launcher reports this as a normal `FAIL`, not a crash.
