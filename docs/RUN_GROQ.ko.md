# Run — Groq (무료)

**한국어** | [English](RUN_GROQ.md)

## 데이터 조건 (프롬프트 학습 / 보존)

- **학습**: 기본적으로 Groq는 프롬프트/출력을 **보존하지 않고 학습에도
  사용하지 않는다**(모든 티어). Zero Data Retention을 전 고객이 켤 수 있다.
- **보존**: 영구 보존 없음. 장애 조사/남용 의심 로그는 최대 30일.
- **용도**: 무료 플랜은 빌드·테스트용. 카드 불필요.
- **한도**(모델별, 무료 플랜): `openai/gpt-oss-120b`, `openai/gpt-oss-20b`,
  `qwen/qwen3.8-27b`는 **10 RPM / 100 RPD**, 8,000 TPM / 200,000 TPD.
  `openai/gpt-oss-safeguard-20b`는 3 RPM / 2,000 TPM, `allam-2-7b`는
  6,000 TPM / 100 RPD. `docs/models` 가격표는 유료 Developer Plan 기준이다 —
  무료 플랜은 같은 엔드포인트를 무료 한도 안에서 쓴다(핑으로 HTTP 200 확인).
  공식 rate-limits 페이지 기준으로 확인한다 — 수치가 자주 바뀐다.

## OpenCode 데이터 조건

OpenCode 내장 제공자는 **제로 리텐션 정책**을 따르고 데이터로 모델 학습을
하지 않지만, 예외가 있다. 무료 모델은 특히:

- **제로 리텐션 + 학습 미사용**: DeepSeek V4.1 Flash 1214 Free, Hy4.1 flash Free.
- **학습 미사용, 30일 보존**: Muse Ember 1.1 Free.
- **개선에 사용 가능**: Crux-Alpha Free, Big Pickle, Tidepool Alpha Free,
  Iceman Free, Flint 1.1 Free.
- **트라이얼 전용**(개인·기밀 데이터 금지): Nemotron 3.5 Lightning / Super VL Free.
- 무료 티어 채팅 모델은 OpenCode에서만 사용 가능하며, 전부 **한정 기간**
  (유료 전환/종료 가능). OpenCode docs의 `console/models` 참고.

## 1. 키 발급

1. <https://console.groq.com/keys>에서 가입. **Google 또는 GitHub 로그인**이
   이메일보다 안정적이다 — 이메일 인증이 `signup_blocked`의 가장 흔한 원인이다.
2. API 키(`gsk_...`)를 한 줄로 저장:

```
~/.config/opencode/groq.key
```

`Code: signup_blocked`가 뜨면 반복 클릭하지 말고 일반 브라우저에서
Google/GitHub 로그인으로 한 번, 몇 시간 쉬었다가 다시 시도한다. VPN/프록시와
반복 시도가 악화시킨다. 지원 문의 시 `Ref` 코드를 그대로 넣는다.

## 2. 연결

공급자는 `baseURL` `https://api.groq.com/openai/v1`, 키는
`{file:~/.config/opencode/groq.key}`로 등록한다. 무료 카탈로그에서 확인된
모델: `openai/gpt-oss-120b`, `openai/gpt-oss-20b`, `qwen/qwen3.8-27b`,
`allam-2-7b`, `openai/gpt-oss-safeguard-20b`.

## 3. 확인 / 프로브

```powershell
$key = Get-Content "$env:USERPROFILE\.config\opencode\groq.key" -Raw
curl.exe -s -m 30 "https://api.groq.com/openai/v1/models" -H "Authorization: Bearer $($key.Trim())"
```

`max_tokens` 60 채팅 프로브가 1초 안쪽에 HTTP 200이면 정상(Groq LPU가
무료 티어 중 가장 빠르다).

## 4. OpenCode에서 사용

`groq/openai/gpt-oss-120b` 같은 모델을 선택한다. 빠른 버스트 워커로 쓰고,
일일 상한이 작으니 핵심 경로에는 의존하지 않는다.

## 5. 쿼터

모델별 RPM/RPD/TPM/TPD. 429면 창이 풀릴 때까지 기다렸다 1회 재시도한다.
Groq 무료 티어는 예고 없이 축소되는 경우가 있으니 429가 계속되면
`console.groq.com/docs/rate-limits`를 다시 확인한다.
