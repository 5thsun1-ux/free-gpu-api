# Run — OpenRouter (무료 모델)

**한국어** | [English](RUN_OPENROUTER.md)

## 데이터 조건 (프롬프트 학습 / 보존)

- **학습**: **하위 모델 제공자**에 따라 달라진다. OpenRouter 자체는
  프롬프트/응답을 남용 방지를 위해서만 보관하고 학습에는 쓰지 않지만,
  **일부 제공자는 보존하고 학습에 쓸 수 있다**. 무료 모델은 유료 모델의
  설정이 그대로 적용되지 않으므로 따로 확인한다.
- **보존**: **ZDR(Zero Data Retention)**을 켜면 남용 탐지/조사 목적 외에는
  보관하지 않는다. 꺼져 있으면 제공자 약관을 따른다.
- **한도**: 무료(`:free`) 모델은 평생 구매 크레딧 $10 미만 계정 기준
  **20 RPM / 50 RPD**, $10 이상 구매 후 **1,000 RPD**. 일일 리셋은
  00:00 UTC. `openrouter/free`는 무료 모델을 골라주는 라우터다.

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

1. <https://openrouter.ai/keys>에서 가입 후 API 키(`sk-or-v1-...`) 생성.
2. 한 줄로 저장:

```
~/.config/opencode/openrouter.key
```

## 2. 연결

공급자는 `baseURL` `https://openrouter.ai/api/v1`, 키는
`{file:~/.config/opencode/openrouter.key}`로 등록한다. `/v1/models`에서
확인된 `:free` 모델만 등록한다. 예: `openrouter/free`,
`google/gemma-4-31b-it:free`, `google/gemma-4-26b-a4b-it:free`,
`nvidia/nemotron-3.5-lightning:free`, `z-ai/glm-5.3:free`,
`recursive/flint-v1.1:free`, `prime-intellect/intellect-4:free`.

## 3. 확인 / 프로브

```powershell
$key = Get-Content "$env:USERPROFILE\.config\opencode\openrouter.key" -Raw
curl.exe -s -m 30 "https://openrouter.ai/api/v1/auth/key" -H "Authorization: Bearer $($key.Trim())"
curl.exe -s -m 30 "https://openrouter.ai/api/v1/models" -H "Authorization: Bearer $($key.Trim())"
```

`openrouter/free` 채팅 프로브가 HTTP 200이고 응답에 실제 사용 모델이
표시되면 정상이다.

## 4. OpenCode에서 사용

`:free` 모델이나 `openrouter/free`를 선택한다. 민감한 프롬프트가 있을 수
있으면 OpenRouter 설정에서 **ZDR**을 켠다 — 무료 모델은 ZDR 없이는
제공자별로 보존/학습할 수 있다.

## 5. 쿼터

`:free` 모델 20 RPM / 50 RPD($10+ 구매 후 1,000 RPD). 429면 일일 리셋
(00:00 UTC)까지 기다리거나 체인의 다음 모델로 넘어간다. 무료 모델 명단은
자주 바뀌므로 404가 나면 `/v1/models`를 다시 확인한다.
