# DeepSeek — web chat + API

**English** | [한국어](DEEPSEEK.ko.md)

DeepSeek has no genuinely free API. The free option is the web chat;
the API needs a paid key.

## Web chat

| | |
|---|---|
| URL | <https://chat.deepseek.com/> |
| Auth | Browser login (web UI only) |

GUI: `tools/api_buttons.py` → 5 · DeepSeek → **채팅 연결**.

## API

| | |
|---|---|
| Base URL | `https://api.deepseek.com/v1` |
| Models | `deepseek-chat`, `deepseek-reasoner` |
| Key | `~/.config/opencode/deepseek.key` (paid key) |

## Blocking notice

Web chat (`chat.deepseek.com`) may be blocked by country, network, or
DNS policy. A connection failure may be network blocking, not a key or
config problem. If the web chat fails: (1) use a VPN/proxy, (2) use the
DeepSeek API with a key, (3) fall back to the higher-priority providers
(Gemini → EXAONE → Kaggle → Colab).

## Dedicated-account warning (API bypass)

Web-chat API bypass can get the account blocked. Use an account
**created only for API bypass**, never your main account. Even a
dedicated account can be blocked — prefer the official API key.

## Current status (honest)

No `~/.config/opencode/deepseek.key` exists as of 2026-12-27, so the
launcher reports the API as missing and offers the web chat only.
