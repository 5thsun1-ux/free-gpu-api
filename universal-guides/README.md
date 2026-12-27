# 범용 지시서 — 어느 PC에서나 쓰는 로컬 AI 공방 안내서

이 폴더는 **특정 PC(사용자 계정·드라이브·GPU·RAM 용량)에 의존하지 않도록 다시 쓴 지시서 모음**입니다.
다른 PC에 같은 로컬 AI 도구들을 설치하거나, 이 저장소의 스크립트를 복사해 쓸 때 이 문서들을 보세요.

| 파일 | 내용 |
|---|---|
| [`00-common-guide.md`](00-common-guide.md) | **먼저 읽기** — 하드웨어별 구성 선택, 공통 폴더·변수, 동시 실행 금지 규칙, PowerShell 주의사항, **스크립트 경로 수정 표** |
| [`image-studio.md`](image-studio.md) | ComfyUI 기반 이미지 생성 (Anima 1.1 / MOSS SFT) — 설치·운영·트러블슈팅 |
| [`video-studio.md`](video-studio.md) | Wan2.1-T2V-1.3B 영상 생성 GUI/CLI |
| [`tts.md`](tts.md) | Qwen3-TTS 1.7B CustomVoice 음성 합성 |
| [`ace-music.md`](ace-music.md) | ACE Music V1 Flash 작곡 — 공식 설치기(권장)와 수동 설치 |

## 이 세트의 원칙

- **경로는 변수로** — 모든 명령은 `$AI`(도구 부모 폴더), `$Comfy`(ComfyUI 루트), `$Out`(통합 출력) 같은 변수로 적습니다. 각 문서 첫머리에 값을 넣는 한 줄이 있습니다.
- **검증 범위를 정직하게** — "실측 검증됨"과 "공식 문서 기준 / 미검증"을 구분해서 표시합니다.
- **이 PC(원 제작 환경)의 실측 기록**은 상위 폴더 `기본 프로젝트\`의 원래 지시서들(이름에 `(범용)`이 없는 문서)에 그대로 남아 있습니다.

## 원 제작 PC의 검증 환경 (참고)

| 항목 | 값 |
|---|---|
| OS | Windows 11 64비트 |
| GPU | AMD Radeon 760M iGPU (gfx1103, 시스템 RAM 공유, VRAM 8GB 설정) |
| RAM | 16 GB |
| 백엔드 | PyTorch 2.14.0+ROCm 10.1 / ComfyUI 0.49 (ROCm) |

이 환경에서 그림·영상·TTS·ACE Music 4종 모두 **실제 생성까지 성공**했습니다.
다른 GPU(NVIDIA CUDA, AMD Linux ROCm, Apple silicon, CPU)는 각 도구 문서의 "요구 사항 / 검증 상태" 표에 적은 대로 **문서 기반이며 이 저장소에서 직접 검증하지 않은 경로**가 포함되어 있습니다.

## 빠른 길잡이

1. [`00-common-guide.md`](00-common-guide.md)를 읽고 `$AI`, `$Comfy`, `$Out` 값을 정합니다.
2. 내 PC 사양에 맞는 도구부터 하나씩 설치합니다. (ComfyUI를 쓰는 그림·영상 공방은 ComfyUI를 한 번만 설치하면 공유합니다.)
3. 한 번에 **한 도구만** 실행합니다. (공통 안내 6장)
4. 스크립트를 복사해 쓸 때는 공통 안내 8장의 **경로 수정 표**를 따릅니다.
