# DGX Spark에서 Drama-3-Japanese v2 세팅

**[English](DRAMA3_JAPANESE.md)** | 한국어

일본어 단화자 TTS: Fish Audio Drama 3의 파인튜닝
(`Aratako/Drama-3-Japanese-v2`), **SGLang-Omni**로 서빙합니다.

## 왜 DGX Spark인가

| | |
|---|---|
| 모델 | 총 35.9B 파라미터: BF16 3.69B + **F8_E4M3 32.21B**(FP8 MoE 전문가) |
| 가중치 | 총 약 39.6 GB |
| Spark | NVIDIA GB10, **통합 메모리 128 GB**, CUDA, Linux aarch64 |
| 적재 | 가중치가 여유 있게 들어가고, KV·오디오 디코드에 메모리 충분 |

TPU는 실전 부적합: 체크포인트가 `bsgemm-moe`(CUDA MoE 커널)이고 참조
서버가 SGLang-Omni(CUDA)입니다. Kaggle T4 ×2(32 GB)도 39.6 GB에는 부족합니다.

## 설치 (DGX Spark, Linux)

```bash
# 1) Python 3.11+ venv, 그다음 SGLang-Omni (Drama 3 지원 버전)
python3 -m venv ~/venvs/sgl-omni
source ~/venvs/sgl-omni/bin/activate
pip install -U pip
pip install "sglang[all]" "sglang-omni"   # 정확한 릴리스는 SGLang-Omni Drama 3 쿠크북 확인
```

또는 `tools/drama3_spark.sh`를 실행하세요(`nvidia-smi` 확인 → venv → 설치 → 서빙 → 스모크 테스트).

## 서빙

```bash
sgl-omni serve --model-path Aratako/Drama-3-Japanese-v2 --port 8000
```

OpenAI 호환 오디오 엔드포인트: `POST http://localhost:8000/v1/audio/speech`.

## 생성

```bash
curl http://localhost:8000/v1/audio/speech \
  -H 'Content-Type: application/json' \
  -d '{"input":"[calm, matter-of-fact]手続きは以上です。何かあれば、いつでも聞いてくださいね。","response_format":"wav"}' \
  --output output.wav
```

Voice/Style 캡션은 순서대로 앞에: `[voice: ...][style: ...]text`.
음성 복제: Voice 캡션 대신 같은 화자 참조 클립 최대 3개를 `references`에
(전사문과 함께) 넣습니다.

## 참고

- 일본어 전용, 단화자, 참조 클립 최대 3개.
- 벤치마크(SGLang-Omni v0.3.0): Joyo Kanji 읽기 정확도 94.81%, JVS 음성
  복제 유사도는 베이스 Drama 3보다 약간 낮음.
- 라이선스: Fish Audio Community License 1.0.
- 베이스 모델: `fishaudio/drama-3`. 추론 코드는 상류와 호환 — 모델 경로만 교체.
