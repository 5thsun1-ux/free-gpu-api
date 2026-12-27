# DeepSeek — 웹 채팅 + API

**[English](DEEPSEEK.md)** | 한국어

DeepSeek에는 진짜 무료 API가 없습니다. 무료는 웹 채팅, API는 유료 키입니다.

## 웹 채팅

| | |
|---|---|
| URL | <https://chat.deepseek.com/> |
| 인증 | 브라우저 로그인 (웹 UI만) |

GUI: `tools/api_buttons.py` → 5 · DeepSeek → **채팅 연결**.

## API

| | |
|---|---|
| 베이스 URL | `https://api.deepseek.com/v1` |
| 모델 | `deepseek-chat`, `deepseek-reasoner` |
| 키 | `~/.config/opencode/deepseek.key` (유료 키) |

## 차단 안내

웹 채팅(`chat.deepseek.com`)은 국가·네트워크·DNS 정책에 따라 차단될 수 있습니다.
접속 실패는 키/설정 문제가 아니라 네트워크 차단일 수 있습니다. 웹이 안 되면:
1) VPN/프록시로 우회, 2) API 키로 API 경로 사용, 3) 우선순위(제미나이 → 엑사원 → Kaggle → Colab) 중 살아있는 제공자로 전환.

## 전용 계정 안내 (API 우회)

웹 채팅 API 우회는 계정이 차단될 수 있습니다. 평소 쓰는 계정이 아니라
**API 우회 전용으로 만든 계정**을 사용하세요. 전용 계정도 차단될 수 있으니,
API 키가 있다면 DeepSeek 공식 API를 우선 사용하세요.

## 현재 상태 (정직하게)

2026-12-27 기준 `~/.config/opencode/deepseek.key`가 없습니다. 런처는 API를
없음으로 표시하고 웹 채팅만 제공합니다.
