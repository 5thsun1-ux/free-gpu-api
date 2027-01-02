# Run — NVIDIA NIM (무료 개발자)

**한국어** | [English](RUN_NVIDIA.md)

## 데이터 조건 (프롬프트 학습 / 보존)

- **학습**: 무료 엔드포인트 콘텐츠를 개선에 쓸 수 있다는 출처가 있어,
  **학습 가능으로 간주**한다. 유료/엔터프라이즈 NIM은 더 엄격하다.
- **보존**: 세션이 끝나면 저장·사용하지 않으나 일부 예외가 있다
  (파인튜닝 데이터, 보안 로그 등).
- **용도**: 무료 개발자 접근은 **프로토타이핑/테스트 전용**(API Trial Terms).
  상용 사용은 유료 플랜이 필요하다.
- **한도**: 무료 Developer Program 회원 기준 약 **40 RPM / 10,000회/일**
  (모델·트래픽에 따라 변동).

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

1. 무료 NVIDIA Developer Program 가입: <https://build.nvidia.com/>.
2. <https://build.nvidia.com/settings/api-keys>에서 키 생성(`nvapi-...`).
3. 한 줄로 저장:

```
~/.config/opencode/nvidia.key
```

## 2. 연결

공급자는 `baseURL` `https://integrate.api.nvidia.com/v1`, 키는
`{file:~/.config/opencode/nvidia.key}`로 등록한다. `opencode.json`을 백업한
뒤, 계정 `/v1/models`에서 확인된 모델로 채운다. 예:
`nvidia/nemotron-3.5-lightning-30b-a3b`, `qwen/qwen4-35b-a3b`,
`nvidia/nemotron-3.5-super-vl-120b-a12b`, `z-ai/glm-5.3-flash`.

## 3. 확인 / 프로브

```powershell
$key = Get-Content "$env:USERPROFILE\.config\opencode\nvidia.key" -Raw
curl.exe -s -m 30 "https://integrate.api.nvidia.com/v1/models" -H "Authorization: Bearer $($key.Trim())"
```

`max_tokens` 60 채팅 프로브가 HTTP 200이면 정상. thinking 모델은 답이
`reasoning_content`에 들어간다.

## 4. OpenCode에서 사용

`nvidia/nemotron-3.5-lightning-30b-a3b` 같은 모델을 선택한다. 프로토타이핑·
평가 전용으로 쓰고, 상용 워크로드로 가면 유료 플랜으로 옮긴다.

## 5. 쿼터

무료 회원 기준 약 40 RPM / 10,000회/일(모델별 상이). 429면 대기 후 1회
재시도하고, 병렬 연타를 피한다. 무료 엔드포인트 모델은 교체되므로 404가
나면 `/v1/models`를 다시 확인한다.
