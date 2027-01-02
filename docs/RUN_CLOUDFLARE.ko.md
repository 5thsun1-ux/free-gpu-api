# Run — Cloudflare Workers AI (무료)

**한국어** | [English](RUN_CLOUDFLARE.md)

## 데이터 조건 (프롬프트 학습 / 보존)

- **학습**: Cloudflare는 Workers AI로 처리된 고객 콘텐츠를 **AI 모델
  학습에 사용하지 않는다.**
- **보존**: 표준 추론은 응답 후 보존하지 않는다 (상태 유지 기능과
  안전/보안/법적 예외 제외).
- **한도**: 무료 할당 **10,000 Neurons/일** (전 모델 합산, 00:00 UTC
  리셋). 소진 후 하드 스톱. 일부 신모델은 Workers Paid 플랜이 필요하다.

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

1. <https://dash.cloudflare.com/>에 무료 계정으로 로그인.
2. **계정 ID**를 확인한다 — 대시보드 URL의 32자 16진수 구간:
   `https://dash.cloudflare.com/<ACCOUNT_ID>/...`
3. **Workers AI** 권한의 API 토큰을 발급해 한 줄로 저장:

```
~/.config/opencode/cloudflare.key
```

Workers AI 전용 토큰은 API로 계정 목록을 읽을 수 없으므로 계정 ID는
대시보드 URL에서 가져온다.

## 2. 연결

공급자는 `baseURL`
`https://api.cloudflare.com/client/v4/accounts/<ACCOUNT_ID>/ai/v1`, 키는
`{file:~/.config/opencode/cloudflare.key}`로 등록한다. 무료 할당에서
확인된 모델만 등록한다. 예: `@cf/openai/gpt-oss-120b`,
`@cf/meta/llama-3.3-70b-instruct-fp8-fast`. 카탈로그의 유료 모델은
무료 플랜에서 **402**가 난다.

## 3. 확인 / 프로브

```powershell
$key = Get-Content "$env:USERPROFILE\.config\opencode\cloudflare.key" -Raw
$acct = "<ACCOUNT_ID>"
curl.exe -s -m 30 "https://api.cloudflare.com/client/v4/accounts/$acct/ai/models?per_page=100" -H "Authorization: Bearer $($key.Trim())"
```

무료 모델(`@cf/openai/gpt-oss-120b`) 채팅 프로브가 HTTP 200이면 정상.
402면 무료 할당이 아닌 모델이다.

## 4. OpenCode에서 사용

`@cf/openai/gpt-oss-120b` 같은 무료 할당 모델을 선택한다. Neurons 예산은
모든 Workers AI 모델이 공유하므로, 한 모델로 많이 쓰면 다른 모델도
같이 닳는다.

## 5. 쿼터

10,000 Neurons/일(00:00 UTC 리셋). "daily free allocation used up"(4006)
오류면 리셋까지 기다리거나 체인의 다른 제공자로 넘어간다.
