# 엑사원 (무료) — OpenCode 제공자

**[English](EXAONE.md)** | 한국어

LG 엑사원 무료 API를 OpenAI 호환 엔드포인트로 연결합니다.

## 엔드포인트

| | |
|---|---|
| 베이스 URL | `https://api.exaone.ai/v1` |
| 모델 | `k-exaone_v2.5` (제공 모델은 딱 하나) |
| 키 | `~/.config/opencode/exaone.key` |
| 인증 | `Authorization: Bearer <key>` |

## 설치

1. <https://docs.exaone.ai/ko/docs/overview>에서 키 발급.
2. `~/.config/opencode/exaone.key`에 저장.
3. GUI: `tools/api_buttons.py` → 2 · 엑사원 → **연결 테스트** → **저장**.

## 현재 상태 (정직하게)

2026-12-27 기준 저장된 키는 **HTTP 401 `invalid api key`**를 반환합니다.
새 키가 필요합니다. 런처는 이를 크래시가 아닌 `FAIL`로 표시합니다.
