#!/usr/bin/env python3
"""Button-style launcher for the free API sources (priority 1-6).

Each source is a name row with action buttons; clicking the name expands a
detail panel (connection info, key, model selection, tests, save) below it,
like the Gemini panel in the reference screenshots. Clicking a model / connect
button activates that way; only one stays active.

Run:  .\\.venv\\Scripts\\python.exe api_buttons.py   (or api-buttons.lnk on the Desktop)
"""

import json
import re
import shutil
import subprocess
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import ttk

import free_api_hub as hub
import setup_gemini_provider as gem

BASE = Path(__file__).resolve().parent

GEMINI_KEY_URL = "https://aistudio.google.com/app/api-keys"
EXAONE_DOC_URL = "https://docs.exaone.ai/ko/docs/overview"

LANG_FILE = Path.home() / ".config" / "opencode" / "api_buttons_lang.json"
LANGS = ["en", "ko", "ja", "zh-CN", "zh-TW"]
LANG_NAMES = {"en": "English", "ko": "한국어", "ja": "日本語", "zh-CN": "简体中文", "zh-TW": "繁體中文"}

# key -> {lang: text}. Missing keys fall back to English, then the key.
STRINGS = {
    "title": {"en": "Free API Launcher — click a button to connect", "ko": "Free API 런처 — 버튼을 누르면 바로 연결합니다",
              "ja": "Free API ランチャー — ボタンを押すとすぐ接続します", "zh-CN": "Free API 启动器 — 点击按钮立即连接",
              "zh-TW": "Free API 啟動器 — 點擊按鈕立即連接"},
    "subtitle": {"en": "Click a button to load it. Only one at a time — others release automatically.",
                 "ko": "버튼을 누르면 바로 로드합니다. 한 번에 하나만 — 다른 버튼은 자동으로 풀립니다.",
                 "ja": "ボタンを押すとすぐ読み込みます。同時に1つだけ — 他のボタンは自動で解除されます。",
                 "zh-CN": "点击按钮立即加载。同时只能一个 — 其他按钮会自动释放。", "zh-TW": "點擊按鈕立即載入。同時只能一個 — 其他按鈕會自動釋放。"},
    "selected_none": {"en": "Selected: none", "ko": "선택: 없음", "ja": "選択：なし", "zh-CN": "已选：无", "zh-TW": "已選：無"},
    "server_stopped": {"en": "Server: stopped — click a button to connect", "ko": "서버: 중지됨 — 버튼을 누르면 해당 방식으로 연결됩니다",
                       "ja": "サーバー：停止中 — ボタンを押すとその方式で接続されます",
                       "zh-CN": "服务器：已停止 — 点击按钮按对应方式连接", "zh-TW": "伺服器：已停止 — 點擊按鈕按對應方式連接"},
    "free_ram": {"en": "Free RAM: —", "ko": "여유 RAM: —", "ja": "空き RAM：—", "zh-CN": "空闲 RAM：—", "zh-TW": "閒置 RAM：—"},
    "free_ram_unknown": {"en": "Free RAM: unknown", "ko": "여유 RAM: 미확인", "ja": "空き RAM：不明", "zh-CN": "空闲 RAM：未知", "zh-TW": "閒置 RAM：未知"},
    "stop": {"en": "Stop", "ko": "중지", "ja": "停止", "zh-CN": "停止", "zh-TW": "停止"},
    "close": {"en": "Close", "ko": "닫기", "ja": "閉じる", "zh-CN": "关闭", "zh-TW": "關閉"},
    "connect_test": {"en": "Connection test", "ko": "연결 테스트", "ja": "接続テスト", "zh-CN": "连接测试", "zh-TW": "連接測試"},
    "save": {"en": "Save", "ko": "저장", "ja": "保存", "zh-CN": "保存", "zh-TW": "儲存"},
    "load_key": {"en": "Load key", "ko": "키 불러오기", "ja": "キーを読み込む", "zh-CN": "加载密钥", "zh-TW": "載入金鑰"},
    "api_addr": {"en": "API address:", "ko": "API 주소:", "ja": "API アドレス：", "zh-CN": "API 地址：", "zh-TW": "API 位址："},
    "model": {"en": "Model:", "ko": "모델:", "ja": "モデル：", "zh-CN": "模型：", "zh-TW": "模型："},
    "api_key": {"en": "API Key:", "ko": "API Key:", "ja": "API キー：", "zh-CN": "API Key：", "zh-TW": "API Key："},
    "model_list": {"en": "Model list", "ko": "모델 목록", "ja": "モデル一覧", "zh-CN": "模型列表", "zh-TW": "模型清單"},
    "status_unchecked": {"en": "Connection unchecked", "ko": "연결 미확인", "ja": "接続未確認", "zh-CN": "连接未确认", "zh-TW": "連接未確認"},
    "key_missing": {"en": "No API key", "ko": "API Key가 없습니다", "ja": "API キーがありません", "zh-CN": "没有 API Key", "zh-TW": "沒有 API Key"},
    "saved": {"en": "Saved — key file + OpenCode provider ({n} chars)", "ko": "저장 완료 — 키 파일 + OpenCode 제공자 ({n}자)",
              "ja": "保存完了 — キーファイル + OpenCode プロバイダー（{n}文字）",
              "zh-CN": "保存完成 — 密钥文件 + OpenCode 提供者（{n} 个字符）", "zh-TW": "儲存完成 — 金鑰檔案 + OpenCode 提供者（{n} 個字元）"},
    "connected": {"en": "Connected — {model} ({info})", "ko": "연결 성공 — {model} ({info})", "ja": "接続成功 — {model}（{info}）",
                  "zh-CN": "连接成功 — {model}（{info}）", "zh-TW": "連接成功 — {model}（{info}）"},
    "failed": {"en": "Connection failed — {model} ({info})", "ko": "연결 실패 — {model} ({info})", "ja": "接続失敗 — {model}（{info}）",
               "zh-CN": "连接失败 — {model}（{info}）", "zh-TW": "連接失敗 — {model}（{info}）"},
    "gemini_title": {"en": "1 · Gemini (free)", "ko": "1 · 제미나이 (무료)", "ja": "1 · Gemini（無料）", "zh-CN": "1 · Gemini（免费）", "zh-TW": "1 · Gemini（免費）"},
    "nvidia_title": {"en": "2 · NVIDIA NIM (free developer)", "ko": "2 · 엔비디아 NIM (무료 개발자)", "ja": "2 · NVIDIA NIM（無料デベロッパー）",
                     "zh-CN": "2 · NVIDIA NIM（免费开发者）", "zh-TW": "2 · NVIDIA NIM（免費開發者）"},
    "groq_title": {"en": "3 · Groq (free)", "ko": "3 · Groq (무료)", "ja": "3 · Groq（無料）", "zh-CN": "3 · Groq（免费）", "zh-TW": "3 · Groq（免費）"},
    "openrouter_title": {"en": "4 · OpenRouter (free models)", "ko": "4 · OpenRouter (무료 모델)", "ja": "4 · OpenRouter（無料モデル）",
                         "zh-CN": "4 · OpenRouter（免费模型）", "zh-TW": "4 · OpenRouter（免費模型）"},
    "cloudflare_title": {"en": "5 · Cloudflare Workers AI (free)", "ko": "5 · Cloudflare Workers AI (무료)", "ja": "5 · Cloudflare Workers AI（無料）",
                         "zh-CN": "5 · Cloudflare Workers AI（免费）", "zh-TW": "5 · Cloudflare Workers AI（免費）"},
    "exaone_title": {"en": "6 · EXAONE (free)", "ko": "6 · 엑사원 (무료)", "ja": "6 · EXAONE（無料）", "zh-CN": "6 · EXAONE（免费）", "zh-TW": "6 · EXAONE（免費）"},
    "kaggle_title": {"en": "7 · Kaggle (free GPU)", "ko": "7 · Kaggle (무료 GPU)", "ja": "7 · Kaggle（無料 GPU）", "zh-CN": "7 · Kaggle（免费 GPU）", "zh-TW": "7 · Kaggle（免費 GPU）"},
    "tpu_title": {"en": "8 · Kaggle TPU v5e-8 (free TPU)", "ko": "8 · Kaggle TPU v5e-8 (무료 TPU)", "ja": "8 · Kaggle TPU v5e-8（無料 TPU）",
                  "zh-CN": "8 · Kaggle TPU v5e-8（免费 TPU）", "zh-TW": "8 · Kaggle TPU v5e-8（免費 TPU）"},
    "colab_title": {"en": "9 · Colab (free GPU)", "ko": "9 · Colab (무료 GPU)", "ja": "9 · Colab（無料 GPU）", "zh-CN": "9 · Colab（免费 GPU）", "zh-TW": "9 · Colab（免費 GPU）"},
    "deepseek_title": {"en": "10 · DeepSeek", "ko": "10 · DeepSeek", "ja": "10 · DeepSeek", "zh-CN": "10 · DeepSeek", "zh-TW": "10 · DeepSeek"},
    "local_title": {"en": "11 · Local AI (engine · model)", "ko": "11 · 로컬 AI (엔진 선택 · 모델 선택)", "ja": "11 · ローカル AI（エンジン · モデル）",
                    "zh-CN": "11 · 本地 AI（引擎 · 模型）", "zh-TW": "11 · 本地 AI（引擎 · 模型）"},
    # Feature descriptions (what each free API is good for, and its catch)
    "gemini_feature": {"en": "Fastest free tier here: Flash-Lite 500 RPD × 4. Prompts are logged for improvement (human review possible).",
                       "ko": "여기 무료 중 가장 빠름: Flash-Lite 500 RPD × 4. 프롬프트는 개선용으로 기록됨(사람 검토 가능).",
                       "ja": "ここで最も速い無料層：Flash-Lite 500 RPD × 4。プロンプトは改善用に記録される（人間レビューあり得る）。",
                       "zh-CN": "这里最快的免费层：Flash-Lite 500 RPD × 4。提示词会记录用于改进（可能有人类审核）。",
                       "zh-TW": "這裡最快的免費層：Flash-Lite 500 RPD × 4。提示詞會記錄用於改進（可能有人類審核）。"},
    "nvidia_feature": {"en": "Big catalog (Nemotron 30B/120B/550B, Qwen4, GLM). ~40 RPM / 10k/day. Prototyping only; thinking models answer in reasoning_content.",
                       "ko": "모델 다양: Nemotron 30B/120B/550B, Qwen4, GLM. 약 40 RPM / 10,000회/일. 프로토타이핑 전용, thinking 모델은 답이 reasoning_content에 들어감.",
                       "ja": "カタログ豊富（Nemotron 30B/120B/550B、Qwen4、GLM）。約 40 RPM / 10,000回/日。プロトタイプ専用。thinking モデルは答えが reasoning_content に入る。",
                       "zh-CN": "目录丰富（Nemotron 30B/120B/550B、Qwen4、GLM）。约 40 RPM / 10,000 次/日。仅供原型；思考模型答案在 reasoning_content 中。",
                       "zh-TW": "目錄豐富（Nemotron 30B/120B/550B、Qwen4、GLM）。約 40 RPM / 10,000 次/日。僅供原型；思考模型答案在 reasoning_content 中。"},
    "groq_feature": {"en": "Fastest inference (0.2–0.5s). No prompt retention / no training. Free Plan: 10 RPM / 100 RPD. Google/GitHub login avoids signup_blocked.",
                     "ko": "추론 최속(0.2–0.5초). 프롬프트 보존·학습 없음. 무료 플랜: 10 RPM / 100 RPD. Google/GitHub 로그인이 signup_blocked 회피.",
                     "ja": "推論が最速（0.2–0.5秒）。プロンプト保持・学習なし。無料プラン：10 RPM / 100 RPD。Google/GitHub ログインで signup_blocked を回避。",
                     "zh-CN": "推理最快（0.2–0.5 秒）。不保留提示词、不训练。免费计划：10 RPM / 100 RPD。用 Google/GitHub 登录可避开 signup_blocked。",
                     "zh-TW": "推論最快（0.2–0.5 秒）。不保留提示詞、不訓練。免費計劃：10 RPM / 100 RPD。用 Google/GitHub 登入可避開 signup_blocked。"},
    "openrouter_feature": {"en": "One key for many free models incl. Gemma 4. 20 RPM / 50 RPD (1,000 after $10 bought). Free models may retain/train — enable ZDR.",
                           "ko": "Gemma 4 등 무료 모델 다수, 키 하나로. 20 RPM / 50 RPD($10+ 구매 후 1,000). 무료 모델은 보존·학습 가능 — ZDR 켜기.",
                           "ja": "Gemma 4 などの無料モデル多数を1キーで。20 RPM / 50 RPD（$10+ 購入後 1,000）。無料モデルは保持・学習あり得る — ZDR を有効化。",
                           "zh-CN": "一个密钥覆盖 Gemma 4 等众多免费模型。20 RPM / 50 RPD（购买 $10+ 后 1,000）。免费模型可能保留/训练 — 开启 ZDR。",
                           "zh-TW": "一個金鑰涵蓋 Gemma 4 等眾多免費模型。20 RPM / 50 RPD（購買 $10+ 後 1,000）。免費模型可能保留/訓練 — 開啟 ZDR。"},
    "cloudflare_feature": {"en": "10,000 Neurons/day shared across all models. GPT-OSS 120B is fast; paid catalog models return 402. Account ID comes from the dashboard URL.",
                           "ko": "10,000 Neurons/일 전 모델 합산. GPT-OSS 120B는 빠름, 유료 모델은 402. 계정 ID는 대시보드 URL에서 확인.",
                           "ja": "10,000 Neurons/日を全モデルで共有。GPT-OSS 120B は高速、有料モデルは 402。アカウント ID はダッシュボード URL から確認。",
                           "zh-CN": "10,000 Neurons/日全模型共享。GPT-OSS 120B 很快，有付费模型返回 402。帐户 ID 在控制台 URL 中。",
                           "zh-TW": "10,000 Neurons/日全模型共享。GPT-OSS 120B 很快，有付費模型返回 402。帳戶 ID 在控制台 URL 中。"},
    "exaone_feature": {"en": "Korean-specialized free API (single model). Key only in ~/.config/opencode/exaone.key.",
                       "ko": "한국어 특화 무료 API(단일 모델). 키는 ~/.config/opencode/exaone.key에만 저장.",
                       "ja": "韓国語特化の無料 API（単一モデル）。キーは ~/.config/opencode/exaone.key のみ。",
                       "zh-CN": "韩语专精免费 API（单一模型）。密钥仅存于 ~/.config/opencode/exaone.key。",
                       "zh-TW": "韓語專精免費 API（單一模型）。金鑰僅存於 ~/.config/opencode/exaone.key。"},
    "kaggle_feature": {"en": "Free rented T4 GPU (30h/week). Empty on each rent: push kernel → wait → PUBLIC_URL/API_KEY.",
                       "ko": "무료 임대 T4 GPU(30h/주). 매번 비어 나옴: 커널 푸시 → 대기 → PUBLIC_URL/API_KEY.",
                       "ja": "無料レンタル T4 GPU（30h/週）。毎回空：カーネル push → 待機 → PUBLIC_URL/API_KEY。",
                       "zh-CN": "免费租赁 T4 GPU（30 小时/周）。每次为空：推送内核 → 等待 → PUBLIC_URL/API_KEY。",
                       "zh-TW": "免費租賃 T4 GPU（30 小時/週）。每次為空：推送核心 → 等待 → PUBLIC_URL/API_KEY。"},
    "colab_feature": {"en": "Free rented T4 (session up to 12h, may be preempted). Interactive use only.",
                      "ko": "무료 임대 T4(세션 최대 12h, 선점 종료 가능). 대화형 사용만.",
                      "ja": "無料レンタル T4（セッション最大 12h、先取り終了あり）。対話型のみ。",
                      "zh-CN": "免费租赁 T4（会话最长 12 小时，可能被抢占）。仅交互式使用。", "zh-TW": "免費租賃 T4（會話最長 12 小時，可能被搶佔）。僅互動式使用。"},
    "tpu_feature": {"en": "Free rented TPU v5e-8 (separate pool: 20h/week, session max 9h). Needs Persona verification. Language only — no CUDA media.",
                    "ko": "무료 임대 TPU v5e-8 (별도 풀: 20h/주, 세션 최대 9h). Persona 인증 필요. 언어 모델 전용 — CUDA 미디어 없음.",
                    "ja": "無料レンタル TPU v5e-8（別プール：20h/週、セッション最大 9h）。Persona 認証必須。言語モデル専用 — CUDA メディアなし。",
                    "zh-CN": "免费租赁 TPU v5e-8（独立配额：20 小时/周，会话最长 9 小时）。需 Persona 验证。仅语言模型 — 无 CUDA 媒体。",
                    "zh-TW": "免費租賃 TPU v5e-8（獨立配額：20 小時/週，會話最長 9 小時）。需 Persona 認證。僅語言模型 — 無 CUDA 媒體。"},
    "deepseek_feature": {"en": "Free = web chat only (dedicated account). Paid API key needed for api.deepseek.com.",
                         "ko": "무료는 웹 채팅만(전용 계정). api.deepseek.com은 유료 키 필요.",
                         "ja": "無料は Web チャットのみ（専用アカウント）。api.deepseek.com は有料キー必須。",
                         "zh-CN": "免费仅限网页聊天（专用帐户）。api.deepseek.com 需要付费密钥。", "zh-TW": "免費僅限網頁聊天（專用帳戶）。api.deepseek.com 需要付費金鑰。"},
    "local_feature": {"en": "No quota, runs on this PC. One engine at a time; switching restarts the server.",
                      "ko": "쿼터 없음, 이 PC에서 실행. 엔진은 한 번에 하나, 전환 시 서버 재시작.",
                      "ja": "クォータなし、この PC で実行。同時に1エンジン、切替で再起動。",
                      "zh-CN": "无配额，在本机运行。同时一个引擎，切换时重启服务器。", "zh-TW": "無配額，在本機運行。同時一個引擎，切換時重啟伺服器。"},
    "key_hint": {"en": "Click the address to open the key page, paste the key, then [Connection test] → [Save].",
                 "ko": "아래 주소를 눌러 키 발급 창으로 이동한 뒤, 발급받은 키를 API Key 칸에 넣고 [연결 테스트] → [저장] 하세요.",
                 "ja": "下のアドレスでキー発行ページを開き、キーを API キー欄に入れて [接続テスト] → [保存] してください。",
                 "zh-CN": "点击地址打开密钥页面，粘贴密钥，然后 [连接测试] → [保存]。", "zh-TW": "點擊位址開啟金鑰頁面，貼上金鑰，然後 [連接測試] → [儲存]。"},
    "feat_data_title": {"en": "Data conditions — prompt training / retention", "ko": "데이터 조건 — 프롬프트 학습 / 보존",
                        "ja": "データ条件 — プロンプト学習 / 保全", "zh-CN": "数据条件 — 提示词训练 / 保留",
                        "zh-TW": "數據條件 — 提示詞訓練 / 保留"},
    "feat_tier_title": {"en": "Top free tiers (no card needed)", "ko": "상시 무료 티어 (카드 없이 계속 사용)",
                        "ja": "常時無料ティア（カード不要）", "zh-CN": "常时免费层（无需信用卡）", "zh-TW": "常時免費層（無需信用卡）"},
    "feat_training": {"en": "Training:", "ko": "프롬프트 학습:", "ja": "プロンプト学習：", "zh-CN": "提示词训练：", "zh-TW": "提示詞訓練："},
    "feat_retention": {"en": "Retention:", "ko": "보존:", "ja": "保全：", "zh-CN": "保留：", "zh-TW": "保留："},
    "feat_free": {"en": "Free terms:", "ko": "무료 조건의 함정:", "ja": "無料条件の落とし穴：", "zh-CN": "免费条件陷阱：", "zh-TW": "免費條件陷阱："},
    "feat_limit": {"en": "Limit:", "ko": "한도:", "ja": "上限：", "zh-CN": "配额：", "zh-TW": "配額："},
    "feat_feature": {"en": "Feature:", "ko": "특징:", "ja": "特徴：", "zh-CN": "特点：", "zh-TW": "特點："},
    "feat_note": {"en": "Figures change often — confirm on each provider's official docs before relying on them.",
                  "ko": "수치는 자주 바뀝니다 — 믿기 전에 각 제공자 공식 문서를 확인하세요.",
                  "ja": "数値は頻繁に変わります — 頼る前に各提供者の公式ドキュメントを確認してください。",
                  "zh-CN": "数字经常变化 — 依赖前请确认各提供者的官方文档。", "zh-TW": "數字經常變化 — 依賴前請確認各提供者的官方文件。"},
}

# Right-hand feature sidebar data, per language.
# Data table: (company, training, retention, free-terms catch)
# Tier table: (company, limit, feature)
FEATURE_DATA = {
    "en": {
        "data": [
            ("Groq", "None by default (all tiers)", "No retention by default (abuse logs up to 30 days)", "ZDR for all customers — cleanest"),
            ("Cloudflare Workers AI", "None (official)", "Standard inference not retained", "10,000 Neurons/day, then hard stop"),
            ("NVIDIA NIM", "Some sources: usable for training", "Not retained after session (some exceptions)", "Prototyping only — production needs paid plan"),
            ("OpenRouter", "Depends on underlying provider", "Free models may be retained", "Without ZDR, free models default to retain + train"),
            ("Google Gemini free", "Used to improve (Unpaid Services Terms)", "Prompt logging, human review", "Core of this pool, but avoid sensitive data"),
        ],
        "tier": [
            ("Google Gemini", "Flash-Lite 15 RPM / 500 RPD, Gemma 30 RPM / 14,400 RPD", "Already in pool. Most generous"),
            ("Groq", "gpt-oss-120b/20b, Qwen3.8-27B: 10 RPM / 100 RPD, 8K TPM / 200K TPD (Free Plan)", "Very fast; price list is paid Developer Plan — Free Plan uses same endpoints"),
            ("NVIDIA NIM", "About 40 RPM, 80+ models (Llama, DeepSeek-R1…)", "integrate.api.nvidia.com/v1, OpenAI format, free developer program, prototyping only"),
            ("Cloudflare Workers AI", "10,000 Neurons/day (all models, UTC 00:00 reset)", "Llama 3.3 70B, GPT-OSS 120B, Qwen 3.8, etc."),
            ("OpenRouter (:free)", "20 RPM / 50 RPD (1,000/day after $10+ bought)", "Free-model router, auto failover"),
        ],
    },
    "ko": {
        "data": [
            ("Groq", "기본 없음 (전 티어)", "기본 보존 없음 (남용 로그 최대 30일)", "ZDR 전 고객 가능. 가장 깨끗함"),
            ("Cloudflare Workers AI", "없음 (공식 명시)", "표준 추론 보존 없음", "10,000 Neurons/일 후 하드 스톱"),
            ("NVIDIA NIM", "일부 출처: 학습 사용 가능", "세션 후 미보존 (일부 예외)", "프로토타이핑 전용 — 상용 사용 금지 조항"),
            ("OpenRouter", "하위 제공자에 따라 다름", "무료 모델은 보존/학습 가능", "ZDR 설정 안 하면 기본이 \"보존 + 학습 가능\""),
            ("Google Gemini 무료", "학습·개선에 사용 (Unpaid Services Terms)", "프롬프트·코드 로깅, 인간 리뷰 포함", "지금 풀의 주력이나 민감 데이터엔 부적합"),
        ],
        "tier": [
            ("Google Gemini", "Flash-Lite 15 RPM/500 RPD, Gemma 30 RPM/14,400 RPD", "이미 풀에 있음. 가장 넉넉함"),
            ("Groq", "gpt-oss-120b/20b, Qwen3.8-27B 등: 10 RPM / 100 RPD, 8K TPM / 200K TPD (무료 플랜)", "매우 빠름. 가격표는 유료 Developer Plan — 무료 플랜은 같은 엔드포인트를 한도 안에서"),
            ("NVIDIA NIM", "약 40 RPM, 80+ 모델 (Llama, DeepSeek-R1…)", "integrate.api.nvidia.com/v1, OpenAI 호환. 무료 개발자 프로그램 가입으로만. 프로토타이핑용"),
            ("Cloudflare Workers AI", "10,000 Neurons/일 (전 모델 합산, UTC 00:00 리셋)", "Llama 3.3 70B, GPT-OSS 120B, Qwen 3.8 등"),
            ("OpenRouter (:free)", "20 RPM / 50 RPD (크레딧 $10+ 구매 시 1,000/일)", "무료 모델 라우터, 자동 failover"),
        ],
    },
    "ja": {
        "data": [
            ("Groq", "デフォルトでなし（全ティア）", "デフォルトで保持なし（濫用ログ最大30日）", "ZDR は全顧客。最もクリーン"),
            ("Cloudflare Workers AI", "なし（公式明記）", "標準推論は保持なし", "10,000 Neurons/日でハードストップ"),
            ("NVIDIA NIM", "一部出典：学習に使用可", "セッション後非保持（一部例外）", "プロトタイピング専用 — 本番利用は有料プラン"),
            ("OpenRouter", "下位提供者次第", "無料モデルは保持/学習あり得る", "ZDR 未設定ならデフォルトで「保持＋学習可」"),
            ("Google Gemini 無料", "学習・改善に使用（Unpaid Services Terms）", "プロンプト・コード記録、人間レビュー含む", "プールの主力だが機密データには不向き"),
        ],
        "tier": [
            ("Google Gemini", "Flash-Lite 15 RPM/500 RPD、Gemma 30 RPM/14,400 RPD", "既にプールにあり。最も手厚い"),
            ("Groq", "gpt-oss-120b/20b、Qwen3.8-27B 等：10 RPM / 100 RPD、8K TPM / 200K TPD（無料プラン）", "非常に速い。価格表は有料 Developer Plan — 無料プランは同エンドポイントを上限内で"),
            ("NVIDIA NIM", "約 40 RPM、80+ モデル（Llama、DeepSeek-R1…）", "integrate.api.nvidia.com/v1、OpenAI 互換。無料開発者プログラムのみ。プロトタイプ用"),
            ("Cloudflare Workers AI", "10,000 Neurons/日（全モデル合算、UTC 00:00 リセット）", "Llama 3.3 70B、GPT-OSS 120B、Qwen 3.8 等"),
            ("OpenRouter (:free)", "20 RPM / 50 RPD（$10+ 購入で 1,000/日）", "無料モデルルーター、自動 failover"),
        ],
    },
    "zh-CN": {
        "data": [
            ("Groq", "默认无（所有层级）", "默认不保留（滥用日志最长 30 天）", "ZDR 对所有客户开放 — 最干净"),
            ("Cloudflare Workers AI", "无（官方明示）", "标准推理不保留", "10,000 Neurons/日后硬停止"),
            ("NVIDIA NIM", "部分来源：可用于训练", "会话后不保留（部分例外）", "仅供原型 — 正式使用需付费计划"),
            ("OpenRouter", "取决于底层提供者", "免费模型可能保留/训练", "未开 ZDR 时免费模型默认为“保留+可训练”"),
            ("Google Gemini 免费", "用于学习·改进（Unpaid Services Terms）", "提示词/代码记录，含人工审核", "本池主力，但不适合敏感数据"),
        ],
        "tier": [
            ("Google Gemini", "Flash-Lite 15 RPM/500 RPD，Gemma 30 RPM/14,400 RPD", "已在池中。最宽松"),
            ("Groq", "gpt-oss-120b/20b、Qwen3.8-27B 等：10 RPM / 100 RPD，8K TPM / 200K TPD（免费计划）", "非常快；价格表为付费 Developer Plan — 免费计划在同一端点内限额使用"),
            ("NVIDIA NIM", "约 40 RPM，80+ 模型（Llama、DeepSeek-R1…）", "integrate.api.nvidia.com/v1，OpenAI 兼容。免费开发者计划。仅原型"),
            ("Cloudflare Workers AI", "10,000 Neurons/日（全模型，UTC 00:00 重置）", "Llama 3.3 70B、GPT-OSS 120B、Qwen 3.8 等"),
            ("OpenRouter (:free)", "20 RPM / 50 RPD（买 $10+ 后 1,000/日）", "免费模型路由器，自动 failover"),
        ],
    },
    "zh-TW": {
        "data": [
            ("Groq", "預設無（所有層級）", "預設不保留（濫用日誌最長 30 天）", "ZDR 對所有客戶開放 — 最乾淨"),
            ("Cloudflare Workers AI", "無（官方明示）", "標準推理不保留", "10,000 Neurons/日後硬停止"),
            ("NVIDIA NIM", "部分來源：可用於訓練", "會話後不保留（部分例外）", "僅供原型 — 正式使用需付費計劃"),
            ("OpenRouter", "取決於底層提供者", "免費模型可能保留/訓練", "未開 ZDR 時免費模型預設為「保留+可訓練」"),
            ("Google Gemini 免費", "用於學習·改進（Unpaid Services Terms）", "提示詞/程式碼記錄，含人工審核", "本池主力，但不適合敏感資料"),
        ],
        "tier": [
            ("Google Gemini", "Flash-Lite 15 RPM/500 RPD，Gemma 30 RPM/14,400 RPD", "已在池中。最寬鬆"),
            ("Groq", "gpt-oss-120b/20b、Qwen3.8-27B 等：10 RPM / 100 RPD，8K TPM / 200K TPD（免費計劃）", "非常快；價格表為付費 Developer Plan — 免費計劃在同一端點內限額使用"),
            ("NVIDIA NIM", "約 40 RPM，80+ 模型（Llama、DeepSeek-R1…）", "integrate.api.nvidia.com/v1，OpenAI 相容。免費開發者計劃。僅原型"),
            ("Cloudflare Workers AI", "10,000 Neurons/日（全模型，UTC 00:00 重置）", "Llama 3.3 70B、GPT-OSS 120B、Qwen 3.8 等"),
            ("OpenRouter (:free)", "20 RPM / 50 RPD（買 $10+ 後 1,000/日）", "免費模型路由器，自動 failover"),
        ],
    },
}

COLAB_MODELS = [
    ("inkling-2-mini", "SQ-10"),
    ("inkling-2-mini", "SQ-15"),
    ("qwen4-35b-a3b", "GSQ-RCO-IQ2_S"),
]


def free_ram_gb():
    try:
        import ctypes
        class MEMEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]
        m = MEMEX()
        m.dwLength = ctypes.sizeof(MEMEX)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return m.ullAvailPhys / 1024 ** 3
    except Exception:
        return None


def kernel_src_dir():
    """serve_strata.py source: local work tree first, then the GitHub layout."""
    for cand in (BASE / "serve-strata", BASE.parent / "kernels" / "kaggle-strata-qwen4",
                 BASE / "kernels" / "kaggle-strata-qwen4"):
        if (cand / "serve_strata.py").exists():
            return cand
    return BASE / "serve-strata"


def colab_dir():
    """Colab runner dir: local work tree first, then the GitHub layout (colab/)."""
    for cand in (BASE / "serve-strata-colab", BASE.parent / "colab", BASE / "colab"):
        if (cand / "serve_strata_colab.py").exists():
            return cand
    return BASE / "serve-strata-colab"


def build_kernel_dir(family, model, base_dir):
    """Copy serve-strata into a temp kernel dir with family/model defaults set."""
    src = kernel_src_dir()
    slug = f"kaggle-strata-{family}"
    dst = Path(base_dir) / slug
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    script = (src / "serve_strata.py").read_text(encoding="utf-8")
    script = re.sub(r'FAMILY = os\.environ\.get\("STRATA_FAMILY", "[^"]+"\)',
                    f'FAMILY = os.environ.get("STRATA_FAMILY", "{family}")', script)
    script = re.sub(r'MODEL = os\.environ\.get\("STRATA_MODEL", "[^"]+"\)',
                    f'MODEL = os.environ.get("STRATA_MODEL", "{model}")', script)
    script = re.sub(r'CONTEXT = os\.environ\.get\("CONTEXT", "[^"]+"\)',
                    'CONTEXT = os.environ.get("CONTEXT", "256k")', script)
    (dst / "serve_strata.py").write_text(script, encoding="utf-8", newline="")
    (dst / "kernel-metadata.json").write_text(json.dumps({
        "id": f"your-kaggle-username/{slug}", "title": slug, "code_file": "serve_strata.py",
        "language": "python", "kernel_type": "script", "is_private": True,
        "enable_gpu": True, "enable_internet": True,
        "machine_shape": "NvidiaTeslaT4",
        "dataset_sources": [], "kernel_sources": [], "competition_sources": [],
        "model_sources": [],
    }, indent=2), encoding="utf-8")
    return dst


def colab_launch_script(family, model, port="8081"):
    """Variant of colab_launch_server.py with family/model baked in."""
    return f'''import os, subprocess, sys

log = "/content/strata-colab.log"
env = dict(os.environ)
env["PYTHONUNBUFFERED"] = "1"
env["WORK_DIR"] = "/content/strata-work"
env["STRATA_FAMILY"] = "{family}"
env["STRATA_MODEL"] = "{model}"
env["PORT"] = "{port}"
env["CONTEXT"] = "256k"

out = open(log, "w")
proc = subprocess.Popen(
    [sys.executable, "/content/serve_strata_colab.py"],
    stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
    start_new_session=True, env=env, cwd="/content",
)
print("launched pid", proc.pid, "log", log)
'''


class Buttons(tk.Tk):
    def __init__(self):
        super().__init__()
        self.lang = self._load_lang()
        self.title(self.t("title"))
        self.geometry("1280x940")
        self.minsize(1120, 800)
        self.active_key = None
        self.busy = False
        self.local_port = None
        self.colab_first_seen = None
        self.buttons = {}
        self.panels = {}
        self._ram_started = False
        self._build()
        self.refresh_ram()

    # ---- i18n ---------------------------------------------------------
    @staticmethod
    def _load_lang() -> str:
        try:
            lang = json.loads(LANG_FILE.read_text(encoding="utf-8")).get("lang")
            if lang in LANGS:
                return lang
        except Exception:
            pass
        return "ko"

    def _save_lang(self):
        try:
            LANG_FILE.parent.mkdir(parents=True, exist_ok=True)
            LANG_FILE.write_text(json.dumps({"lang": self.lang}, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass

    def t(self, key: str, **fmt) -> str:
        s = STRINGS.get(key, {})
        text = s.get(self.lang) or s.get("en") or key
        return text.format(**fmt) if fmt else text

    def set_lang(self, lang: str):
        if lang in LANGS and lang != self.lang:
            self.lang = lang
            self._save_lang()
            self._rebuild()

    def _rebuild(self):
        """Rebuild the whole window in the current language (state resets)."""
        for w in self.winfo_children():
            w.destroy()
        self.title(self.t("title"))
        self.buttons, self.panels = {}, {}
        self._build()

    # -- layout ---------------------------------------------------------
    def _build(self):
        head = ttk.Frame(self, padding=(10, 10, 10, 4))
        head.pack(fill=tk.X)
        ttk.Label(head, text=self.t("title"), font=("", 16, "bold")).pack(anchor="w")
        ttk.Label(head, text=self.t("subtitle"), foreground="#555").pack(anchor="w")
        lang_box = ttk.Combobox(head, values=[LANG_NAMES[l] for l in LANGS], width=12, state="readonly")
        lang_box.set(LANG_NAMES[self.lang])
        lang_box.pack(anchor="e", pady=(2, 0))
        lang_box.bind("<<ComboboxSelected>>",
                      lambda e: self.set_lang(LANGS[[LANG_NAMES[l] for l in LANGS].index(lang_box.get())]))
        # One scroll for the whole content: section list (left) + feature
        # tables (right) are laid out fully inside the scrollable body, so
        # only the single outer scrollbar moves when going below.
        self._build_scroll()
        self._features_sidebar(self.right_body)
        self._gemini()
        self._nvidia()
        self._groq()
        self._openrouter()
        self._cloudflare()
        self._exaone()
        self._kaggle()
        self._kaggle_tpu()
        self._colab()
        self._deepseek()
        self._local()
        foot = ttk.Frame(self, padding=(10, 6, 10, 10))
        foot.pack(fill=tk.X)
        self.sel_label = ttk.Label(foot, text=self.t("selected_none"), font=("", 10, "bold"))
        self.sel_label.pack(anchor="w")
        self.srv_label = ttk.Label(foot, text=self.t("server_stopped"))
        self.srv_label.pack(anchor="w")
        self.ram_label = ttk.Label(foot, text=self.t("free_ram"))
        self.ram_label.pack(anchor="w")
        bar = ttk.Frame(foot)
        bar.pack(fill=tk.X, pady=(8, 0))
        ttk.Button(bar, text=self.t("stop"), command=self.stop_all).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(bar, text=self.t("close"), command=self.destroy).pack(side=tk.RIGHT)
        ttk.Label(foot, wraplength=760, foreground="#777",
                  text="버튼 값은 측정 시점의 컨텍스트(ctx)와 프리필 / 디코드(t/s)이며 실제 환경·플랫폼·메모리 상태에 따라 달라질 수 있습니다. "
                       "무료 등급은 연결이 끊기면 다음 모델로 전환하세요. 최대 컨텍스트는 컨텍스트를 크게 쓰는 대신 가속을 끕니다. "
                       "설정이 같은 모델은 버튼 하나로 통합됩니다. 모델·설정 변경은 자동으로 서버를 재시작해 적용됩니다.").pack(anchor="w", pady=(8, 0))

    def _build_scroll(self):
        outer = ttk.Frame(self, padding=8)
        outer.pack(fill=tk.BOTH, expand=True)
        self.canvas = tk.Canvas(outer, highlightthickness=0)
        sb = ttk.Scrollbar(outer, orient="vertical", command=self.canvas.yview)
        self.body = ttk.Frame(self.canvas, padding=4)
        self._body_win = self.canvas.create_window((0, 0), window=self.body, anchor="nw")
        self.body.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._body_win, width=e.width))
        self.canvas.configure(yscrollcommand=sb.set)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        main = ttk.Frame(self.body)
        main.pack(fill=tk.X)
        main.columnconfigure(0, weight=3)
        main.columnconfigure(1, weight=1, minsize=430)
        self.left_body = ttk.Frame(main, padding=(0, 0, 8, 0))
        self.left_body.grid(row=0, column=0, sticky="nsew")
        self.right_body = ttk.Frame(main)
        self.right_body.grid(row=0, column=1, sticky="nsew")

    def _features_sidebar(self, parent):
        """Right-hand panel: data conditions + top free-tier limits (5 languages).

        Packed directly (no inner scroll) so it unfolds all the way down;
        the single outer scrollbar in _build_scroll handles going below.
        """
        def block(title, rows, kind):
            frame = ttk.LabelFrame(parent, text=title, padding=6)
            frame.pack(fill=tk.X, pady=(0, 8))
            for row in rows:
                ttk.Label(frame, text=row[0], font=("", 11, "bold")).pack(anchor="w", pady=(4, 1))
                if kind == "data":
                    pairs = ((self.t("feat_training"), row[1]), (self.t("feat_retention"), row[2]),
                             (self.t("feat_free"), row[3]))
                else:
                    pairs = ((self.t("feat_limit"), row[1]), (self.t("feat_feature"), row[2]))
                for head, val in pairs:
                    ttk.Label(frame, text=f"{head} {val}", wraplength=400, foreground="#333").pack(
                        anchor="w", pady=0)
            return frame

        data = FEATURE_DATA.get(self.lang, FEATURE_DATA["en"])
        block(self.t("feat_data_title"), data["data"], "data")
        block(self.t("feat_tier_title"), data["tier"], "tier")
        ttk.Label(parent, text=self.t("feat_note"), wraplength=400, foreground="#777").pack(anchor="w")

    def header_row(self, key, title, quick):
        """Name button (expand toggle) + quick action buttons, panel below.

        Both live inside the scrollable body so sections stack at the top,
        under the fixed title header, instead of being pushed to the bottom.
        """
        head = ttk.Frame(self.left_body, padding=(8, 6, 8, 4))
        head.pack(fill=tk.X)
        btn = ttk.Button(head, text=f"{title}  ▸", width=24, command=lambda: self.toggle(key))
        btn.pack(side=tk.LEFT)
        for label, cmd in quick:
            ttk.Button(head, text=label, command=cmd).pack(side=tk.LEFT, padx=(6, 0))
        panel = ttk.Frame(self.left_body, padding=(14, 2, 14, 10))
        panel.pack(fill=tk.X)
        panel.pack_forget()
        self.panels[key] = panel
        self.buttons[key] = btn
        return panel

    def toggle(self, key):
        panel = self.panels[key]
        if panel.winfo_manager():
            panel.pack_forget()
            self.buttons[key].config(text=self.buttons[key].cget("text").replace("▾", "▸"))
        else:
            panel.pack(fill=tk.X, after=self.buttons[key].master)
            self.buttons[key].config(text=self.buttons[key].cget("text").replace("▸", "▾"))
            self.after(10, lambda: self._scroll_to(panel))

    def _scroll_to(self, widget):
        """Scroll the canvas so the expanded panel is near the top."""
        try:
            widget.update_idletasks()
            body_h = max(self.body.winfo_height(), 1)
            frac = widget.winfo_y() / body_h
            self.canvas.yview_moveto(min(1.0, max(0.0, frac - 0.03)))
        except Exception:
            pass

    def thread(self, fn, *args):
        threading.Thread(target=fn, args=args, daemon=True).start()

    def copy(self, text, what="복사됨"):
        self.clipboard_clear()
        self.clipboard_append(text)
        self.srv_label.config(text=f"서버: {what} — {text[:60]}...")

    def set_active(self, key, text):
        self.active_key = key
        self.sel_label.config(text=f"선택: {text}")

    def refresh_ram(self):
        if not hasattr(self, "ram_label"):
            return
        v = free_ram_gb()
        self.ram_label.config(text=f"Free RAM: {v:.1f} GB" if v is not None else self.t("free_ram_unknown"))
        if not self._ram_started:
            self._ram_started = True
            self.after(30000, self.refresh_ram)

    # -- 1. Gemini ------------------------------------------------------
    def _gemini(self):
        p = self.header_row("gemini", self.t("gemini_title"), [
            (self.t("connect_test"), lambda: self.thread(self.gemini_test)),
            ("모델 연결 체크", lambda: self.thread(self.gemini_check)),
        ])
        # Row 0: key URL button + note
        ttk.Label(p, text=self.t("gemini_feature"), wraplength=760, foreground="#555").grid(row=0, column=0, columnspan=5, sticky="w", pady=(0, 4))
        ttk.Button(p, text=GEMINI_KEY_URL, command=lambda: webbrowser.open(GEMINI_KEY_URL)).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))
        ttk.Label(p, text="아래 주소를 눌러 키 발급 창으로 이동한 뒤, 발급받은 키를 API Key 칸에 넣고 [연결 테스트] → [저장] 하세요.",
                  wraplength=560, foreground="#555").grid(row=0, column=2, columnspan=4, sticky="w", padx=(8, 0), pady=(0, 4))
        # Row 1: API 주소 | 모델 | 모델 목록
        ttk.Label(p, text="API 주소:").grid(row=1, column=0, sticky="w", pady=3)
        self.g_base = ttk.Entry(p)
        self.g_base.insert(0, hub.GEMINI_BASE)
        self.g_base.grid(row=1, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Label(p, text="모델:").grid(row=1, column=2, sticky="w", pady=3)
        self.g_model = ttk.Entry(p)
        self.g_model.insert(0, "gemini-flash-lite-latest")
        self.g_model.grid(row=1, column=3, sticky="ew", padx=(4, 8), pady=3)
        ttk.Button(p, text="모델 목록", command=lambda: self.thread(self.gemini_list)).grid(row=1, column=4, sticky="w", pady=3)
        # Row 2: API Key | 저장 | 키 불러오기
        ttk.Label(p, text="API Key:").grid(row=2, column=0, sticky="w", pady=3)
        self.g_key = ttk.Entry(p, show="*")
        self.g_key.grid(row=2, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Button(p, text="저장", command=self.gemini_save).grid(row=2, column=2, sticky="w", pady=3)
        ttk.Button(p, text="키 불러오기", command=lambda: self._load_into("gemini", self.g_key)).grid(row=2, column=3, sticky="w", pady=3)
        p.columnconfigure(1, weight=1)
        p.columnconfigure(3, weight=1)
        ttk.Label(p, text="제미나이 무료 버전은 서버 용량이 남은 곳에 자동으로 배정하는 방식이라 연결이 안 될 때가 있습니다. "
                           "그럴 때는 [모델 연결 체크]로 지금 실제로 응답하는 모델을 확인하고 그 모델로 바꾸세요. "
                           "모델 연결 체크는 확인된 모델들을 하나씩 호출하므로 수 분 걸리고 무료 티어 호출량을 많이 씁니다. 잘 연결될 때는 누르지 마세요.",
                  wraplength=760, foreground="#555").grid(row=3, column=0, columnspan=5, sticky="w", pady=(6, 2))
        self.g_model_btns = {}
        grid = ttk.Frame(p)
        grid.grid(row=4, column=0, columnspan=5, sticky="ew", pady=2)
        for i, (alias, mid) in enumerate(hub.GEMINI_MODELS):
            b = tk.Button(grid, text=f"models/{mid}", height=1, relief="flat",
                          bg="#f3f4f6", fg="#111", font=("", 10),
                          command=lambda m=mid: self._pick_model(self.g_model, m, "제미나이 모델 선택"))
            b.grid(row=i // 2, column=i % 2, sticky="ew", padx=3, pady=2)
            self.g_model_btns[mid] = b
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)
        self.g_status = ttk.Label(p, text="연결 미확인", foreground="#b45309")
        self.g_status.grid(row=5, column=0, columnspan=5, sticky="w", pady=(4, 0))

    def _pick_model(self, entry, model_id, what):
        entry.delete(0, "end")
        entry.insert(0, model_id)
        self.srv_label.config(text=f"서버: {what} — {model_id}")

    def _load_into(self, name, entry):
        v = hub.read_key(name)
        if not v:
            self.srv_label.config(text=f"서버: {name} 저장된 키가 없습니다.")
            return
        entry.delete(0, "end")
        entry.insert(0, v)
        self.srv_label.config(text=f"서버: {name} 키 불러옴 ({len(v)} chars)")

    def gemini_save(self):
        key = self.g_key.get().strip() or hub.read_key("gemini")
        if not key:
            self.g_status.config(text="저장 실패 — API Key를 입력하세요", foreground="#c0392b")
            return
        hub.write_key("gemini", key)
        cfg = gem.load_config()
        prov = gem.ensure_provider(cfg)
        base = self.g_base.get().strip()
        if base:
            prov["settings"]["baseURL"] = base.rstrip("/")
        mid = self.g_model.get().strip()
        if mid:
            prov.setdefault("models", {}).setdefault("gemini-flash-lite-latest", {})["modelID"] = mid
        gem.save_config(cfg)
        self.g_status.config(text=f"저장 완료 — 키 파일 + OpenCode 제공자 (model={mid or '?'})", foreground="#1a7f37")
        self.srv_label.config(text=f"서버: 제미나이 키 저장됨 ({len(key)} chars)")

    def gemini_test(self):
        key = self.g_key.get().strip() or hub.read_key("gemini")
        mid = self.g_model.get().strip() or "gemini-flash-lite-latest"
        if not key:
            self.g_status.config(text="연결 실패 — API Key가 없습니다", foreground="#c0392b")
            return
        ok, info = hub.probe_chat(self.g_base.get().strip() or hub.GEMINI_BASE, key, mid)
        self.g_status.config(text=f"연결 {'성공' if ok else '실패'} — {mid} ({info})",
                             foreground="#1a7f37" if ok else "#c0392b")
        if ok:
            self.set_active("gemini", f"Gemini {mid}")
            self.srv_label.config(text=f"서버: 제미나이 연결됨 — {mid} ({info})")

    def gemini_check(self):
        key = self.g_key.get().strip() or hub.read_key("gemini")
        if not key:
            self.g_status.config(text="모델 연결 체크 실패 — API Key가 없습니다", foreground="#c0392b")
            return
        self.g_status.config(text="모델 연결 체크 중… (모델별 RPM 한도에 맞춰 간격을 두고 호출)", foreground="#b45309")
        prev = None
        for alias, mid in hub.GEMINI_MODELS:
            if prev:
                rpm = (hub.GEMINI_LIMITS.get(prev) or (15, 0, 0))[0]
                time.sleep(60.0 / rpm * 1.1)  # stay under the previous model's RPM
            prev = mid
            ok, info = hub.probe_chat(hub.GEMINI_BASE, key, mid)
            b = self.g_model_btns.get(mid)
            if b:
                b.configure(bg="#d9ecd9" if ok else "#f6d9d9")
            if ok:
                self._pick_model(self.g_model, mid, "제미나이 모델 연결 체크")
                self.g_status.config(text=f"연결 성공 — {mid} ({info})", foreground="#1a7f37")
                self.set_active("gemini", f"Gemini {mid}")
                return
        self.g_status.config(text="연결 실패 — 확인된 모델 전부가 응답하지 않습니다", foreground="#c0392b")

    def gemini_list(self):
        key = self.g_key.get().strip() or hub.read_key("gemini")
        if not key:
            self.g_status.config(text="모델 목록 실패 — API Key가 없습니다", foreground="#c0392b")
            return
        status, data = hub.http_json("GET", (self.g_base.get().strip() or hub.GEMINI_BASE).rstrip("/") + "/models", key)
        ids = [d.get("id") for d in data.get("data") or []]
        if status == 200:
            self.g_status.config(text=f"모델 목록: HTTP {status} — 전체 {len(ids)}개 (응답 확인된 {len(hub.GEMINI_MODELS)}개만 체크 대상)",
                                 foreground="#1a7f37")
        else:
            self.g_status.config(text=f"모델 목록 실패: HTTP {status} {json.dumps(data)[:120]}", foreground="#c0392b")

    # -- cloud free APIs (NVIDIA / Groq / OpenRouter / Cloudflare) --------
    def _cloud_panel(self, key, title_key, feature_key, key_url, base, models):
        p = self.header_row(key, self.t(title_key), [
            (self.t("connect_test"), lambda: self.thread(self.cloud_test, key)),
            (self.t("save"), lambda: self.cloud_save(key)),
        ])
        if not hasattr(self, "cloud"):
            self.cloud = {}
        ttk.Button(p, text=key_url, command=lambda: webbrowser.open(key_url)).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))
        ttk.Label(p, text=self.t("key_hint"), wraplength=560, foreground="#555").grid(
            row=0, column=2, columnspan=4, sticky="w", padx=(8, 0), pady=(0, 4))
        ttk.Label(p, text=self.t(feature_key), wraplength=760, foreground="#555").grid(
            row=1, column=0, columnspan=5, sticky="w", pady=(2, 6))
        ttk.Label(p, text=self.t("api_addr")).grid(row=2, column=0, sticky="w", pady=3)
        base_entry = ttk.Entry(p)
        base_entry.insert(0, base)
        base_entry.grid(row=2, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Label(p, text=self.t("model")).grid(row=2, column=2, sticky="w", pady=3)
        model_box = ttk.Combobox(p, values=models, width=34, state="readonly")
        model_box.set(models[0] if models else "")
        model_box.grid(row=2, column=3, sticky="ew", padx=(4, 8), pady=3)
        ttk.Button(p, text=self.t("model_list"), command=lambda: self.thread(self.cloud_list, key)).grid(
            row=2, column=4, sticky="w", pady=3)
        ttk.Label(p, text=self.t("api_key")).grid(row=3, column=0, sticky="w", pady=3)
        key_entry = ttk.Entry(p, show="*")
        key_entry.grid(row=3, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Button(p, text=self.t("load_key"), command=lambda: self._load_into(key, key_entry)).grid(
            row=3, column=2, sticky="w", pady=3)
        p.columnconfigure(1, weight=1)
        p.columnconfigure(3, weight=1)
        status = ttk.Label(p, text=self.t("status_unchecked"), foreground="#b45309")
        status.grid(row=4, column=0, columnspan=5, sticky="w", pady=(4, 0))
        self.cloud[key] = {"base": base_entry, "model": model_box, "key": key_entry,
                           "status": status, "models": models}
        return p

    def _nvidia(self):
        self._cloud_panel("nvidia", "nvidia_title", "nvidia_feature", hub.NVIDIA_KEY_URL,
                          hub.NVIDIA_BASE, hub.NVIDIA_MODELS)

    def _groq(self):
        p = self._cloud_panel("groq", "groq_title", "groq_feature", hub.GROQ_KEY_URL,
                              hub.GROQ_BASE, hub.GROQ_MODELS)
        # Free Plan also includes TTS / STT / prompt-guard models (non-chat).
        ttk.Label(p, text="Free Plan media / guard:").grid(row=5, column=0, sticky="w", pady=(6, 3))
        ttk.Button(p, text="TTS 테스트 (Orpheus EN)", command=lambda: self.thread(self.groq_tts_test)).grid(
            row=5, column=1, sticky="w", pady=(6, 3))
        ttk.Button(p, text="전사 테스트 (Whisper turbo)", command=lambda: self.thread(self.groq_stt_test)).grid(
            row=5, column=2, sticky="w", pady=(6, 3))
        ttk.Button(p, text="Prompt Guard 테스트", command=lambda: self.thread(self.groq_guard_test)).grid(
            row=5, column=3, sticky="w", pady=(6, 3))
        self.g_media_status = ttk.Label(p, text="Orpheus는 콘솔 플레이그라운드에서 약관 수락 후 사용 가능", foreground="#555")
        self.g_media_status.grid(row=6, column=0, columnspan=5, sticky="w", pady=(2, 0))

    def groq_tts_test(self):
        w = self.cloud["groq"]
        key = w["key"].get().strip() or hub.read_key("groq")
        if not key:
            self.g_media_status.config(text=self.t("key_missing"), foreground="#c0392b")
            return
        ok, info = hub.probe_tts(w["base"].get().strip() or hub.GROQ_BASE, key,
                                 hub.GROQ_TTS_MODELS[0][0], hub.GROQ_TTS_MODELS[0][1])
        self.g_media_status.config(text=f"Orpheus EN: {'OK' if ok else 'FAIL'} — {info}",
                                   foreground="#1a7f37" if ok else "#c0392b")

    def groq_stt_test(self):
        w = self.cloud["groq"]
        key = w["key"].get().strip() or hub.read_key("groq")
        if not key:
            self.g_media_status.config(text=self.t("key_missing"), foreground="#c0392b")
            return
        ok, info = hub.probe_transcribe(w["base"].get().strip() or hub.GROQ_BASE, key, "whisper-large-v3-turbo")
        self.g_media_status.config(text=f"Whisper turbo: {'OK' if ok else 'FAIL'} — {info}",
                                   foreground="#1a7f37" if ok else "#c0392b")

    def groq_guard_test(self):
        w = self.cloud["groq"]
        key = w["key"].get().strip() or hub.read_key("groq")
        if not key:
            self.g_media_status.config(text=self.t("key_missing"), foreground="#c0392b")
            return
        ok, info = hub.probe_chat(w["base"].get().strip() or hub.GROQ_BASE, key, hub.GROQ_GUARD_MODELS[0])
        self.g_media_status.config(text=f"Prompt Guard 22M: {'OK' if ok else 'FAIL'} — {info}",
                                   foreground="#1a7f37" if ok else "#c0392b")

    def _openrouter(self):
        self._cloud_panel("openrouter", "openrouter_title", "openrouter_feature",
                          hub.OPENROUTER_KEY_URL, hub.OPENROUTER_BASE, hub.OPENROUTER_MODELS)

    def _cloudflare(self):
        acct = hub.cloudflare_account_id()
        base = hub.CLOUDFLARE_BASE.format(account_id=acct) if acct else hub.CLOUDFLARE_BASE
        self._cloud_panel("cloudflare", "cloudflare_title", "cloudflare_feature",
                          hub.CLOUDFLARE_KEY_URL, base, hub.CLOUDFLARE_MODELS)

    def cloud_save(self, key):
        w = self.cloud[key]
        value = w["key"].get().strip() or hub.read_key(key)
        if not value:
            w["status"].config(text=self.t("save") + " — " + self.t("key_missing"), foreground="#c0392b")
            return
        hub.write_key(key, value)
        base = w["base"].get().strip()
        try:
            cfg = json.loads(hub.CONFIG.read_text(encoding="utf-8"))
        except Exception:
            cfg = {}
        prov = cfg.setdefault("providers", {}).setdefault(key, {})
        prov["package"] = "@opencode/ai/providers/openai-compatible"
        prov["compatibility"] = {"reasoningField": "reasoning_content"}
        if base and "{account_id}" not in base:
            prov.setdefault("settings", {})["baseURL"] = base.rstrip("/")
        prov.setdefault("settings", {})["apiKey"] = "{file:~/.config/opencode/%s.key}" % key
        prov["models"] = {}
        for mid in w["models"]:
            prov["models"][mid] = {
                "modelID": mid, "name": "%s (%s)" % (mid, key),
                "capabilities": {"tools": True, "input": ["text", "image"], "output": ["text"],
                                 "reasoning": {"supported": True, "effort": ["low", "medium", "high"]}},
                "limit": {"context": 262144, "input": 262144, "output": 32768},
            }
        backup = hub.CONFIG.with_name(hub.CONFIG.name + ".bak-buttons-%s" % time.strftime("%Y%m%d-%H%M%S"))
        try:
            shutil.copy2(hub.CONFIG, backup)
        except Exception:
            pass
        tmp = hub.CONFIG.with_name(hub.CONFIG.name + ".tmp")
        tmp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        import os as _os
        _os.replace(tmp, hub.CONFIG)
        w["status"].config(text=self.t("saved", n=len(value)), foreground="#1a7f37")
        self.srv_label.config(text=self.t("server_stopped"))

    def cloud_test(self, key):
        w = self.cloud[key]
        value = w["key"].get().strip() or hub.read_key(key)
        mid = w["model"].get().strip() or (w["models"][0] if w["models"] else "")
        base = w["base"].get().strip()
        if not value:
            w["status"].config(text=self.t("connect_test") + " — " + self.t("key_missing"), foreground="#c0392b")
            return
        if not base or "{account_id}" in base:
            w["status"].config(text=self.t("cloudflare_feature") if key == "cloudflare" else "baseURL?", foreground="#c0392b")
            return
        ok, info = hub.probe_chat(base, value, mid)
        w["status"].config(text=self.t("connected", model=mid, info=info) if ok else
                           self.t("failed", model=mid, info=info),
                           foreground="#1a7f37" if ok else "#c0392b")
        if ok:
            self.set_active(key, f"{key} {mid}")

    def cloud_list(self, key):
        w = self.cloud[key]
        value = w["key"].get().strip() or hub.read_key(key)
        base = w["base"].get().strip()
        if not value or not base or "{account_id}" in base:
            w["status"].config(text=self.t("key_missing"), foreground="#c0392b")
            return
        status, data = hub.http_json("GET", base.rstrip("/") + "/models", value)
        ids = [d.get("id") for d in data.get("data") or []]
        w["status"].config(
            text=f"HTTP {status} — {len(ids)} models" if status == 200 else f"HTTP {status}",
            foreground="#1a7f37" if status == 200 else "#c0392b")

    # -- 2. EXAONE ------------------------------------------------------
    def _exaone(self):
        p = self.header_row("exaone", self.t("exaone_title"), [
            (self.t("connect_test"), lambda: self.thread(self.exaone_test)),
            (self.t("save"), self.exaone_save),
        ])
        ttk.Label(p, text=self.t("exaone_feature"), wraplength=760, foreground="#555").grid(row=0, column=0, columnspan=5, sticky="w", pady=(0, 4))
        ttk.Button(p, text=EXAONE_DOC_URL, command=lambda: webbrowser.open(EXAONE_DOC_URL)).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))
        ttk.Label(p, text="제공 모델은 딱 하나(k-exaone_v2.5)입니다. 키는 ~/.config/opencode/exaone.key에만 저장됩니다.",
                  wraplength=560, foreground="#555").grid(row=0, column=2, columnspan=3, sticky="w", padx=(8, 0), pady=(0, 4))
        ttk.Label(p, text="API 주소:").grid(row=1, column=0, sticky="w", pady=3)
        self.e_base = ttk.Entry(p)
        self.e_base.insert(0, hub.EXAONE_BASE)
        self.e_base.grid(row=1, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Label(p, text="모델:").grid(row=1, column=2, sticky="w", pady=3)
        self.e_model = ttk.Entry(p)
        self.e_model.insert(0, hub.EXAONE_MODEL[1])
        self.e_model.grid(row=1, column=3, sticky="ew", padx=(4, 8), pady=3)
        ttk.Label(p, text="API Key:").grid(row=2, column=0, sticky="w", pady=3)
        self.e_key = ttk.Entry(p, show="*")
        self.e_key.grid(row=2, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Button(p, text="키 불러오기", command=lambda: self._load_into("exaone", self.e_key)).grid(row=2, column=2, sticky="w", pady=3)
        p.columnconfigure(1, weight=1)
        p.columnconfigure(3, weight=1)
        self.e_status = ttk.Label(p, text="연결 미확인", foreground="#b45309")
        self.e_status.grid(row=3, column=0, columnspan=5, sticky="w", pady=(4, 0))

    def exaone_save(self):
        key = self.e_key.get().strip() or hub.read_key("exaone")
        if not key:
            self.e_status.config(text="저장 실패 — API Key를 입력하세요", foreground="#c0392b")
            return
        hub.write_key("exaone", key)
        self.e_status.config(text=f"저장 완료 — ~/.config/opencode/exaone.key ({len(key)} chars)", foreground="#1a7f37")

    def exaone_test(self):
        key = self.e_key.get().strip() or hub.read_key("exaone")
        mid = self.e_model.get().strip() or hub.EXAONE_MODEL[1]
        if not key:
            self.e_status.config(text="연결 실패 — API Key가 없습니다", foreground="#c0392b")
            return
        ok, info = hub.probe_chat(self.e_base.get().strip() or hub.EXAONE_BASE, key, mid)
        self.e_status.config(text=f"연결 {'성공' if ok else '실패'} — {mid} ({info})",
                             foreground="#1a7f37" if ok else "#c0392b")
        if ok:
            self.set_active("exaone", f"EXAONE {mid}")
            self.srv_label.config(text=f"서버: EXAONE 연결됨 — {mid} ({info})")

    # -- 3. Kaggle ------------------------------------------------------
    def _kaggle(self):
        p = self.header_row("kaggle", self.t("kaggle_title"), [
            ("연결 신청", lambda: self.thread(self.kaggle_apply)),
            ("상태 새로고침", lambda: self.thread(self.kaggle_refresh)),
        ])
        ttk.Label(p, text=self.t("kaggle_feature"), wraplength=760, foreground="#555").grid(row=0, column=0, columnspan=5, sticky="w", pady=(0, 4))
        self.k_quota = ttk.Label(p, text="쿼터: —", foreground="#555")
        self.k_quota.grid(row=0, column=0, columnspan=5, sticky="w", pady=(0, 4))
        ttk.Label(p, text="커널:").grid(row=1, column=0, sticky="w", pady=3)
        self.k_kernel = ttk.Combobox(p, values=[k[0] for k in hub.KAGGLE_KERNELS], width=32, state="readonly")
        self.k_kernel.set(hub.KAGGLE_KERNELS[0][0])
        self.k_kernel.grid(row=1, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Button(p, text="쿼터 새로고침", command=lambda: self.thread(self.kaggle_quota)).grid(row=1, column=2, sticky="w", pady=3)
        ttk.Label(p, text="커널 URL:").grid(row=2, column=0, sticky="w", pady=3)
        self.k_url = ttk.Entry(p)
        self.k_url.grid(row=2, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Button(p, text="URL에서 커널 추출", command=self.kaggle_from_url).grid(row=2, column=2, sticky="w", pady=3)
        ttk.Label(p, text="엔진(family):").grid(row=3, column=0, sticky="w", pady=3)
        self.k_family = ttk.Combobox(p, values=list(hub.STRATA_FAMILIES), width=20, state="readonly")
        self.k_family.set("qwen4-35b-a3b")
        self.k_family.grid(row=3, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Label(p, text="모델:").grid(row=3, column=2, sticky="w", pady=3)
        self.k_model = ttk.Combobox(p, values=hub.STRATA_FAMILIES["qwen4-35b-a3b"], width=20, state="readonly")
        self.k_model.set("GSQ-RCO-IQ2_S")
        self.k_model.grid(row=3, column=3, sticky="ew", padx=(4, 8), pady=3)
        ttk.Button(p, text="엔진·모델 업로드", command=lambda: self.thread(self.kaggle_upload)).grid(row=3, column=4, sticky="w", pady=3)
        self.k_family.bind("<<ComboboxSelected>>", lambda e: self._sync_kaggle_model())
        ttk.Label(p, text="API 주소:").grid(row=4, column=0, sticky="w", pady=3)
        self.k_api_url = ttk.Entry(p)
        self.k_api_url.grid(row=4, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Button(p, text="복사", command=lambda: self.copy(self.k_api_url.get(), "Kaggle API 주소")).grid(row=4, column=2, sticky="w", pady=3)
        ttk.Label(p, text="API 키:").grid(row=5, column=0, sticky="w", pady=3)
        self.k_api_key = ttk.Entry(p, show="*")
        self.k_api_key.grid(row=5, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Button(p, text="보기/숨기기", command=lambda: self.k_api_key.config(show="" if self.k_api_key.cget("show") else "*")).grid(row=5, column=2, sticky="w", pady=3)
        ttk.Button(p, text="복사", command=lambda: self.copy(self.k_api_key.get(), "Kaggle API 키")).grid(row=5, column=3, sticky="w", pady=3)
        p.columnconfigure(1, weight=1)
        p.columnconfigure(3, weight=1)
        self.k_status = ttk.Label(p, text="연결 미확인", foreground="#b45309")
        self.k_status.grid(row=6, column=0, columnspan=5, sticky="w", pady=(4, 0))

    def _sync_kaggle_model(self):
        self.k_model["values"] = hub.STRATA_FAMILIES.get(self.k_family.get(), [])
        if self.k_model["values"]:
            self.k_model.set(self.k_model["values"][0])

    def kaggle_from_url(self):
        slug = hub.parse_kernel_url(self.k_url.get().strip())
        if slug:
            self.k_kernel.set(slug)
            self.srv_label.config(text=f"서버: Kaggle 커널 선택 — {slug}")
            self.thread(self.kaggle_refresh)
        else:
            self.srv_label.config(text="서버: Kaggle URL에서 커널을 찾지 못했습니다.")

    def kaggle_quota(self):
        out = hub.run_cli(hub.KAGGLE_EXE, ["quota"], timeout=60)
        m = re.search(r"GPU\s+([\d.]+h)\s+([\d.]+h)\s+([\d.]+h)\s+(\S+)", out)
        self.k_quota.config(text=(f"쿼터: GPU 사용 {m.group(1)} / 잔여 {m.group(2)} / 전체 {m.group(3)} (초기화: {m.group(4)})"
                                  if m else f"쿼터: {out.strip().splitlines()[-1] if out.strip() else '확인 실패'}"))

    def kaggle_refresh(self):
        kernel = self.k_kernel.get().strip()
        out = hub.run_cli(hub.KAGGLE_EXE, ["kernels", "status", kernel], timeout=60)
        first = next((ln for ln in out.splitlines() if "KernelWorkerStatus" in ln),
                     out.strip().splitlines()[0] if out.strip() else "")
        if "QUEUED" in first:
            self.k_status.config(text=f"⏳ 대기 중 — {first} (쿼터 소모 없음)", foreground="#b45309")
        elif "RUNNING" in first:
            self.k_status.config(text=f"✅ 접속됨 — {first}", foreground="#1a7f37")
            self.thread(self._kaggle_read_api)
        elif "COMPLETE" in first or "ERROR" in first:
            self.k_status.config(text=f"종료됨 — {first}", foreground="#c0392b")
        else:
            self.k_status.config(text=first or "상태 확인 실패", foreground="#b45309")

    def _kaggle_read_api(self):
        kernel = self.k_kernel.get().strip()
        out = hub.run_cli(hub.KAGGLE_EXE, ["kernels", "logs", kernel], timeout=90)
        m_url = re.search(r"PUBLIC_URL=(https://\S+)", out)
        m_key = re.search(r"API_KEY=(sk-strata-\S+)", out)
        if m_url and m_key:
            self.k_api_url.delete(0, "end"); self.k_api_url.insert(0, m_url.group(1) + "/v1")
            self.k_api_key.delete(0, "end"); self.k_api_key.insert(0, m_key.group(1))

    def kaggle_apply(self):
        kernel = self.k_kernel.get().strip()
        out = hub.run_cli(hub.KAGGLE_EXE, ["kernels", "status", kernel], timeout=60)
        if "RUNNING" not in out and "QUEUED" not in out:
            self.k_status.config(text="연결 신청 중 — 커널 푸시…", foreground="#b45309")
            hub.run_cli(hub.KAGGLE_EXE, ["kernels", "push", "-p", str(kernel_src_dir()),
                                         "--accelerator", "NvidiaTeslaT4"], timeout=180)
        end = time.time() + 60 * 60
        while time.time() < end:
            out = hub.run_cli(hub.KAGGLE_EXE, ["kernels", "status", kernel], timeout=60)
            if "QUEUED" in out:
                self.k_status.config(text="⏳ 대기 중 (QUEUED) — 쿼터 소모 없음", foreground="#b45309")
            elif "RUNNING" in out:
                break
            time.sleep(15)
        else:
            self.k_status.config(text="아직 QUEUED — 나중에 상태 새로고침으로 확인하세요", foreground="#b45309")
            return
        end = time.time() + 30 * 60
        while time.time() < end:
            self._kaggle_read_api()
            if self.k_api_key.get():
                subprocess.run([str(BASE / ".venv" / "Scripts" / "python.exe"),
                                "update_opencode_provider.py", self.k_api_url.get(),
                                self.k_api_key.get(), "qwen4-35b-a3b-gsq-rco-iq2_s"],
                               cwd=str(BASE), capture_output=True, timeout=120)
                self.set_active("kaggle", f"Kaggle {kernel}")
                self.k_status.config(text=f"✅ 접속됨 — {self.k_api_url.get()}", foreground="#1a7f37")
                return
            time.sleep(20)
        self.k_status.config(text="RUNNING — 로그에서 URL/키 미확인", foreground="#b45309")

    def kaggle_upload(self):
        fam, mdl = self.k_family.get(), self.k_model.get()
        dst = build_kernel_dir(fam, mdl, BASE / "kernel-push")
        self.k_status.config(text=f"업로드 중 — {dst.name} (family={fam}, model={mdl})…", foreground="#b45309")
        rc, out = hub.run_cli(hub.KAGGLE_EXE, ["kernels", "push", "-p", str(dst),
                                               "--accelerator", "NvidiaTeslaT4"], timeout=180)
        self.k_status.config(text=f"업로드 {'완료' if rc == 0 else '실패'} — {dst.name} ({out.strip().splitlines()[-1] if out.strip() else ''})",
                             foreground="#1a7f37" if rc == 0 else "#c0392b")
        self.k_kernel.set(f"your-kaggle-username/{dst.name}")
        self.thread(self.kaggle_refresh)

    # -- 8. Kaggle TPU v5e-8 ---------------------------------------------
    def _kaggle_user(self):
        try:
            return json.loads((Path.home() / ".kaggle" / "kaggle.json").read_text(encoding="utf-8")).get("username") or "your-kaggle-username"
        except Exception:
            return "your-kaggle-username"

    def _tpu_kernel(self):
        return f"{self._kaggle_user()}/kaggle-tpu-v5e8"

    def _tpu_src_dir(self):
        for cand in (BASE / "kernels" / "kaggle-tpu-v5e8", BASE.parent / "kernels" / "kaggle-tpu-v5e8",
                     BASE.parent / "kaggle-strata-opencode" / "kernels" / "kaggle-tpu-v5e8"):
            if (cand / "serve_tpu.py").exists():
                return cand
        return BASE / "kernels" / "kaggle-tpu-v5e8"

    def _kaggle_tpu(self):
        p = self.header_row("kaggle-tpu", self.t("tpu_title"), [
            ("연결 신청", lambda: self.thread(self.tpu_apply)),
            ("상태 새로고침", lambda: self.thread(self.tpu_refresh)),
        ])
        ttk.Label(p, text=self.t("tpu_feature"), wraplength=760, foreground="#555").grid(
            row=0, column=0, columnspan=5, sticky="w", pady=(0, 4))
        self.tp_quota = ttk.Label(p, text="쿼터: —", foreground="#555")
        self.tp_quota.grid(row=1, column=0, columnspan=5, sticky="w", pady=(0, 4))
        ttk.Label(p, text="커널:").grid(row=2, column=0, sticky="w", pady=3)
        self.tp_kernel = ttk.Combobox(p, values=[self._tpu_kernel()], width=32, state="readonly")
        self.tp_kernel.set(self._tpu_kernel())
        self.tp_kernel.grid(row=2, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Button(p, text="쿼터 새로고침", command=lambda: self.thread(self.tpu_quota)).grid(
            row=2, column=2, sticky="w", pady=3)
        ttk.Button(p, text="Persona 인증", command=lambda: webbrowser.open("https://www.kaggle.com/settings")).grid(
            row=2, column=3, sticky="w", pady=3)
        ttk.Label(p, text="API 주소:").grid(row=3, column=0, sticky="w", pady=3)
        self.tp_api_url = ttk.Entry(p)
        self.tp_api_url.grid(row=3, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Button(p, text="복사", command=lambda: self.copy(self.tp_api_url.get(), "Kaggle TPU API 주소")).grid(
            row=3, column=2, sticky="w", pady=3)
        ttk.Label(p, text="API 키:").grid(row=4, column=0, sticky="w", pady=3)
        self.tp_api_key = ttk.Entry(p, show="*")
        self.tp_api_key.grid(row=4, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Button(p, text="보기/숨기기", command=lambda: self.tp_api_key.config(show="" if self.tp_api_key.cget("show") else "*")).grid(
            row=4, column=2, sticky="w", pady=3)
        ttk.Button(p, text="복사", command=lambda: self.copy(self.tp_api_key.get(), "Kaggle TPU API 키")).grid(
            row=4, column=3, sticky="w", pady=3)
        p.columnconfigure(1, weight=1)
        p.columnconfigure(3, weight=1)
        self.tp_status = ttk.Label(p, text=self.t("status_unchecked"), foreground="#b45309")
        self.tp_status.grid(row=5, column=0, columnspan=5, sticky="w", pady=(4, 0))

    def _prepare_tpu_dst(self):
        src = self._tpu_src_dir()
        if not (src / "serve_tpu.py").exists():
            raise FileNotFoundError(f"TPU 커널 소스 없음: {src}")
        dst = BASE / "kernel-push" / "kaggle-tpu-v5e8"
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__"))
        meta = json.loads((dst / "kernel-metadata.json").read_text(encoding="utf-8"))
        meta["id"] = self._tpu_kernel()
        (dst / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        return dst

    def tpu_quota(self):
        out = hub.run_cli(hub.KAGGLE_EXE, ["quota"], timeout=60)
        m = re.search(r"TPU\s+([\d.]+h)\s+([\d.]+h)\s+([\d.]+h)\s+(\S+)", out)
        self.tp_quota.config(text=(f"쿼터: TPU 사용 {m.group(1)} / 잔여 {m.group(2)} / 전체 {m.group(3)} (초기화: {m.group(4)})"
                                   if m else "쿼터: TPU 20h/주 (별도 풀) · 세션 최대 9h"))

    def tpu_refresh(self):
        kernel = self.tp_kernel.get().strip() or self._tpu_kernel()
        out = hub.run_cli(hub.KAGGLE_EXE, ["kernels", "status", kernel], timeout=60)
        first = next((ln for ln in out.splitlines() if "KernelWorkerStatus" in ln),
                     out.strip().splitlines()[0] if out.strip() else "")
        if "QUEUED" in first:
            self.tp_status.config(text=f"⏳ 대기 중 — {first} (쿼터 소모 없음)", foreground="#b45309")
        elif "RUNNING" in first:
            self.tp_status.config(text=f"✅ 접속됨 — {first}", foreground="#1a7f37")
            self.thread(self._tpu_read_api)
        elif "COMPLETE" in first or "ERROR" in first:
            self.tp_status.config(text=f"종료됨 — {first}", foreground="#c0392b")
        else:
            self.tp_status.config(text=first or "상태 확인 실패 (Persona 인증 필요)", foreground="#b45309")
        self.thread(self.tpu_quota)

    def _tpu_read_api(self):
        kernel = self.tp_kernel.get().strip() or self._tpu_kernel()
        out = hub.run_cli(hub.KAGGLE_EXE, ["kernels", "logs", kernel], timeout=90)
        m_url = re.search(r"PUBLIC_URL=(https://\S+)", out)
        m_key = re.search(r"API_KEY=(sk-tpu-\S+)", out)
        if m_url and m_key:
            self.tp_api_url.delete(0, "end"); self.tp_api_url.insert(0, m_url.group(1) + "/v1")
            self.tp_api_key.delete(0, "end"); self.tp_api_key.insert(0, m_key.group(1))

    def tpu_apply(self):
        try:
            dst = self._prepare_tpu_dst()
        except FileNotFoundError as exc:
            self.tp_status.config(text=f"소스 없음 — {exc}", foreground="#c0392b")
            return
        self.tp_kernel.set(self._tpu_kernel())
        self.tp_status.config(text="연결 신청 중 — 커널 푸시…", foreground="#b45309")
        hub.run_cli(hub.KAGGLE_EXE, ["kernels", "push", "-p", str(dst), "--accelerator", "TpuV5E8"], timeout=300)
        end = time.time() + 60 * 20
        while time.time() < end:
            out = hub.run_cli(hub.KAGGLE_EXE, ["kernels", "status", self._tpu_kernel()], timeout=60)
            if "QUEUED" in out:
                self.tp_status.config(text="⏳ 대기 중 (QUEUED) — 쿼터 소모 없음", foreground="#b45309")
            elif "RUNNING" in out:
                break
            time.sleep(20)
        else:
            self.tp_status.config(text="아직 QUEUED — 나중에 상태 새로고침으로 확인하세요", foreground="#b45309")
            return
        self.tp_status.config(text="활성화중 — 모델 다운로드/컴파일 중 (수 분)…", foreground="#1a7f37")
        end = time.time() + 30 * 20
        while time.time() < end:
            self._tpu_read_api()
            if self.tp_api_key.get():
                self._register_tpu_provider(self.tp_api_url.get().removesuffix("/v1"), self.tp_api_key.get())
                self.set_active("kaggle-tpu", f"Kaggle TPU {self.tp_api_url.get()}")
                self.tp_status.config(text=f"✅ 접속됨 — {self.tp_api_url.get()}", foreground="#1a7f37")
                return
            time.sleep(20)
        self.tp_status.config(text="RUNNING — 로그에서 URL/키 미확인", foreground="#b45309")

    def _register_tpu_provider(self, url, key):
        try:
            cfg = json.loads(hub.CONFIG.read_text(encoding="utf-8"))
        except Exception:
            return
        prov = cfg.setdefault("providers", {}).setdefault("kaggle-tpu", {})
        prov["name"] = "Kaggle TPU v5e-8 — Muse Glimmer 30B (vLLM-TPU)"
        prov["package"] = "@opencode/ai/providers/openai-compatible"
        prov["compatibility"] = {"reasoningField": "reasoning_content"}
        prov["settings"] = {"baseURL": url.rstrip("/") if url.endswith("/v1") else url.rstrip("/") + "/v1",
                            "apiKey": key}
        prov.setdefault("models", {})["muse-glimmer"] = {
            "modelID": "Muse-Glimmer-1.5-30B",
            "name": "Muse Glimmer 1.5 30B (TPU v5e-8, bf16, 256K)",
            "capabilities": {"tools": True, "input": ["text", "image"], "output": ["text"],
                             "reasoning": {"supported": True, "effort": ["low", "medium", "high"]}},
            "limit": {"context": 262144, "input": 262144, "output": 8192},
        }
        backup = hub.CONFIG.with_name(hub.CONFIG.name + ".bak-tpu-%s" % time.strftime("%Y%m%d-%H%M%S"))
        try:
            shutil.copy2(hub.CONFIG, backup)
        except Exception:
            pass
        tmp = hub.CONFIG.with_name(hub.CONFIG.name + ".tmp")
        tmp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        import os as _os
        _os.replace(tmp, hub.CONFIG)

    # -- 4. Colab -------------------------------------------------------
    def _colab(self):
        p = self.header_row("colab", self.t("colab_title"), [
            ("연결 신청", lambda: self.thread(self.colab_apply)),
            ("상태 새로고침", lambda: self.thread(self.colab_refresh)),
        ])
        ttk.Label(p, text=self.t("colab_feature"), wraplength=760, foreground="#555").grid(row=0, column=0, columnspan=5, sticky="w", pady=(0, 4))
        self.c_status = ttk.Label(p, text=self.t("status_unchecked"), foreground="#b45309")
        self.c_status.grid(row=0, column=0, columnspan=5, sticky="w", pady=(0, 4))
        self.c_time = ttk.Label(p, text="세션 시간: —", foreground="#555")
        self.c_time.grid(row=1, column=0, columnspan=5, sticky="w", pady=(0, 4))
        ttk.Label(p, text="엔진(family):").grid(row=2, column=0, sticky="w", pady=3)
        self.c_family = ttk.Combobox(p, values=list(hub.STRATA_FAMILIES), width=20, state="readonly")
        self.c_family.set("inkling-2-mini")
        self.c_family.grid(row=2, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Label(p, text="모델:").grid(row=2, column=2, sticky="w", pady=3)
        self.c_model = ttk.Combobox(p, values=hub.STRATA_FAMILIES["inkling-2-mini"], width=20, state="readonly")
        self.c_model.set("SQ-10")
        self.c_model.grid(row=2, column=3, sticky="ew", padx=(4, 8), pady=3)
        ttk.Button(p, text="엔진·모델 업로드", command=lambda: self.thread(self.colab_upload)).grid(row=2, column=4, sticky="w", pady=3)
        self.c_family.bind("<<ComboboxSelected>>", lambda e: self._sync_colab_model())
        ttk.Label(p, text="API 주소:").grid(row=3, column=0, sticky="w", pady=3)
        self.c_api_url = ttk.Entry(p)
        self.c_api_url.grid(row=3, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Button(p, text="복사", command=lambda: self.copy(self.c_api_url.get(), "Colab API 주소")).grid(row=3, column=2, sticky="w", pady=3)
        ttk.Label(p, text="API 키:").grid(row=4, column=0, sticky="w", pady=3)
        self.c_api_key = ttk.Entry(p, show="*")
        self.c_api_key.grid(row=4, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Button(p, text="보기/숨기기", command=lambda: self.c_api_key.config(show="" if self.c_api_key.cget("show") else "*")).grid(row=4, column=2, sticky="w", pady=3)
        ttk.Button(p, text="복사", command=lambda: self.copy(self.c_api_key.get(), "Colab API 키")).grid(row=4, column=3, sticky="w", pady=3)
        p.columnconfigure(1, weight=1)
        p.columnconfigure(3, weight=1)

    def _sync_colab_model(self):
        self.c_model["values"] = hub.STRATA_FAMILIES.get(self.c_family.get(), [])
        if self.c_model["values"]:
            self.c_model.set(self.c_model["values"][0])

    def colab_refresh(self):
        out = hub.run_cli(hub.COLAB_EXE, ["sessions"], timeout=60)
        if "strata-t4" in out:
            now = time.time()
            if self.colab_first_seen is None:
                self.colab_first_seen = now
            elapsed = now - self.colab_first_seen
            remaining = max(0, 12 * 3600 - elapsed)
            self.c_status.config(text="✅ 접속됨 — Colab 세션 strata-t4", foreground="#1a7f37")
            self.c_time.config(text=f"세션 시간: 경과 {elapsed/3600:.2f}h / 남은 시간(로컬 추정, 최대 12h): {remaining/3600:.2f}h")
        else:
            self.colab_first_seen = None
            self.c_status.config(text="⏳ 대기 중 — 활성 세션 없음", foreground="#b45309")
            self.c_time.config(text="세션 시간: — (연결 신청으로 시작)")

    def colab_apply(self):
        self.c_status.config(text="연결 신청 중 — 세션 확인…", foreground="#b45309")
        out = hub.run_cli(hub.COLAB_EXE, ["sessions"], timeout=60)
        if "strata-t4" not in out:
            self.c_status.config(text="T4 세션 생성 중…", foreground="#b45309")
            hub.run_cli(hub.COLAB_EXE, ["new", "-s", "strata-t4", "--gpu", "T4"], timeout=180)
        hub.run_cli(hub.COLAB_EXE, ["upload", "-s", "strata-t4",
                                    str(colab_dir() / "serve_strata_colab.py"),
                                    "/content/serve_strata_colab.py"], timeout=120)
        hub.run_cli(hub.COLAB_EXE, ["exec", "-s", "strata-t4", "-f",
                                    str(colab_dir() / "colab_launch_server.py")], timeout=120)
        self.c_status.config(text="서버 시작 중… (최대 15분)", foreground="#b45309")
        end = time.time() + 15 * 60
        while time.time() < end:
            out = hub.run_cli(hub.COLAB_EXE, ["exec", "-s", "strata-t4", "-f",
                                              str(colab_dir() / "colab_poll.py")], timeout=120)
            m_url = re.search(r"PUBLIC_URL=(https://\S+)", out)
            m_key = re.search(r"API_KEY=(sk-strata-\S+)", out)
            if m_url and m_key:
                self.c_api_url.delete(0, "end"); self.c_api_url.insert(0, m_url.group(1) + "/v1")
                self.c_api_key.delete(0, "end"); self.c_api_key.insert(0, m_key.group(1))
                subprocess.run([str(BASE / ".venv" / "Scripts" / "python.exe"),
                                str(colab_dir() / "update_opencode_colab.py"), m_url.group(1),
                                m_key.group(1), "inkling-2-mini-sq-10"],
                               cwd=str(BASE), capture_output=True, timeout=120)
                self.set_active("colab", f"Colab {self.c_family.get()} {self.c_model.get()}")
                self.c_status.config(text=f"✅ 접속됨 — {m_url.group(1)}", foreground="#1a7f37")
                return
            time.sleep(15)
        self.c_status.config(text="서버 시작 타임아웃 — 상태 새로고침으로 확인하세요", foreground="#c0392b")

    def colab_upload(self):
        fam, mdl = self.c_family.get(), self.c_model.get()
        local = colab_dir() / f"colab_launch_{fam}.py"
        local.write_text(colab_launch_script(fam, mdl), encoding="utf-8", newline="")
        self.c_status.config(text=f"업로드 중 — {fam} / {mdl} (colab_launch_{fam}.py)…", foreground="#b45309")
        hub.run_cli(hub.COLAB_EXE, ["upload", "-s", "strata-t4",
                                    str(local),
                                    f"/content/colab_launch_{fam}.py"], timeout=120)
        out = hub.run_cli(hub.COLAB_EXE, ["exec", "-s", "strata-t4", "-f",
                                          str(local)], timeout=120)
        self.c_status.config(text=f"업로드 {'완료' if 'launched pid' in out else '확인 필요'} — {fam} / {mdl} ({out.strip().splitlines()[-1] if out.strip() else ''})",
                             foreground="#1a7f37" if "launched pid" in out else "#b45309")

    # -- 5. DeepSeek ----------------------------------------------------
    def _deepseek(self):
        p = self.header_row("deepseek", self.t("deepseek_title"), [
            ("채팅 연결", lambda: webbrowser.open(hub.DEEPSEEK_WEB)),
            ("연결 테스트", lambda: self.thread(self.deepseek_test)),
        ])
        ttk.Label(p, text=self.t("deepseek_feature"), wraplength=760, foreground="#555").grid(row=0, column=0, columnspan=5, sticky="w", pady=(0, 4))
        ttk.Label(p, text="모델 선택:").grid(row=0, column=0, sticky="w", pady=3)
        self.d_model = ttk.Combobox(p, values=[a for a, _ in hub.DEEPSEEK_MODELS], width=22, state="readonly")
        self.d_model.set("deepseek-chat")
        self.d_model.grid(row=0, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Label(p, text="API 키:").grid(row=0, column=2, sticky="w", pady=3)
        self.d_key = ttk.Entry(p, show="*")
        self.d_key.grid(row=0, column=3, sticky="ew", padx=(4, 8), pady=3)
        ttk.Button(p, text="저장", command=lambda: self._save_simple("deepseek", self.d_key, self.d_status)).grid(row=0, column=4, sticky="w", pady=3)
        ttk.Label(p, text="API 주소:").grid(row=1, column=0, sticky="w", pady=3)
        ttk.Label(p, text=f"{hub.DEEPSEEK_BASE}  (유료 키 필요 — 무료는 웹 채팅)", foreground="#555").grid(row=1, column=1, columnspan=2, sticky="w", padx=(4, 10), pady=3)
        ttk.Button(p, text="API 키 출력 (복사)", command=lambda: self.copy(self.d_key.get().strip() or hub.read_key("deepseek"), "DeepSeek API 키")).grid(row=1, column=3, sticky="w", pady=3)
        ttk.Button(p, text="웹 접속 확인", command=lambda: self.thread(self.deepseek_web_check)).grid(row=1, column=4, sticky="w", pady=3)
        p.columnconfigure(1, weight=1)
        p.columnconfigure(3, weight=1)
        note = tk.Text(p, height=5, wrap="word", font=("", 9))
        note.insert("1.0", hub.DEEPSEEK_NOTICE)
        note.configure(state="disabled")
        note.grid(row=2, column=0, columnspan=5, sticky="ew", pady=4)
        self.d_status = ttk.Label(p, text="연결 미확인", foreground="#b45309")
        self.d_status.grid(row=3, column=0, columnspan=5, sticky="w", pady=(4, 0))

    def _save_simple(self, name, entry, status):
        v = entry.get().strip()
        if not v:
            status.config(text="저장 실패 — API Key를 입력하세요", foreground="#c0392b")
            return
        hub.write_key(name, v)
        status.config(text=f"저장 완료 — ~/.config/opencode/{name}.key ({len(v)} chars)", foreground="#1a7f37")

    def deepseek_test(self):
        mid = dict(hub.DEEPSEEK_MODELS).get(self.d_model.get(), self.d_model.get())
        key = self.d_key.get().strip() or hub.read_key("deepseek")
        if not key:
            self.d_status.config(text="연결 실패 — API 키가 없습니다", foreground="#c0392b")
            return
        ok, info = hub.probe_chat(hub.DEEPSEEK_BASE, key, mid)
        self.d_status.config(text=f"연결 {'성공' if ok else '실패'} — {mid} ({info})",
                             foreground="#1a7f37" if ok else "#c0392b")
        if ok:
            self.set_active("deepseek", f"DeepSeek API {mid}")

    def deepseek_web_check(self):
        try:
            req = urllib.request.Request(hub.DEEPSEEK_WEB, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as r:
                ok, info = r.status in (200, 301, 302, 303, 307), f"HTTP {r.status}"
        except Exception as e:  # noqa: BLE001
            ok, info = False, f"{type(e).__name__}: {e} (차단/네트워크 의심 — 안내문 참고)"
        self.d_status.config(text=f"웹 채팅 {hub.DEEPSEEK_WEB} — {'접속 가능' if ok else '접속 실패'} ({info})",
                             foreground="#1a7f37" if ok else "#c0392b")

    # -- 6. Local AI ----------------------------------------------------
    def _local(self):
        p = self.header_row("local", self.t("local_title"), [
            ("중지", self.stop_local),
            ("상태 확인", lambda: self.thread(self.local_status)),
        ])
        ttk.Label(p, text=self.t("local_feature"), wraplength=760, foreground="#555").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 4))
        providers, _ = hub.load_providers()
        self.l_engine = ttk.Combobox(p, values=[n for n, pp in providers.items()
                                                if (pp.get("baseURL") or "").startswith(("http://127.0.0.1", "http://localhost"))],
                                     width=28, state="readonly")
        if self.l_engine["values"]:
            self.l_engine.set(self.l_engine["values"][0])
        self.l_engine.grid(row=0, column=0, sticky="ew", padx=(0, 8), pady=3)
        ttk.Label(p, text="엔진 선택 → 모델 버튼을 누르면 로드합니다. 한 번에 하나만 — 다른 버튼은 자동으로 풀립니다.",
                  wraplength=760, foreground="#555").grid(row=0, column=1, columnspan=2, sticky="w", pady=3)
        p.columnconfigure(0, weight=1)
        self.l_grid_frame = ttk.Frame(p)
        self.l_grid_frame.grid(row=1, column=0, columnspan=3, sticky="ew", pady=2)
        self.l_status = ttk.Label(p, text="모델 버튼을 누르면 로드합니다.", foreground="#555")
        self.l_status.grid(row=2, column=0, columnspan=3, sticky="w", pady=(4, 0))
        self.l_engine.bind("<<ComboboxSelected>>", lambda e: self._local_rebuild())
        self._local_rebuild()

    def _local_rebuild(self):
        for w in self.l_grid_frame.winfo_children():
            w.destroy()
        name = self.l_engine.get()
        providers, _ = hub.load_providers()
        p = providers.get(name)
        specs = []
        if p:
            for alias, mid in (p.get("models") or {}).items():
                specs.append((alias, mid))
        if not specs:
            specs = [(f, m) for f in hub.STRATA_FAMILIES for m in hub.STRATA_FAMILIES[f]]
        for i, (alias, mid) in enumerate(specs[:12]):
            btn = tk.Button(self.l_grid_frame, text=f"{alias}\n{mid} · ctx 262,144",
                            height=3, anchor="w", justify="left",
                            relief="flat", bg="#f3f4f6", fg="#111", font=("", 10),
                            command=lambda a=alias, m=mid: self.thread(self.local_load, a, m))
            btn.grid(row=i // 2, column=i % 2, sticky="ew", padx=4, pady=3)
            self.buttons[f"local-{name}-{alias}"] = btn
        self.l_grid_frame.columnconfigure(0, weight=1)
        self.l_grid_frame.columnconfigure(1, weight=1)

    def local_load(self, alias, mid):
        name = self.l_engine.get()
        providers, _ = hub.load_providers()
        p = providers.get(name)
        if not p:
            self.l_status.config(text=f"로컬 엔진 없음: {name}", foreground="#c0392b")
            return
        try:
            port = urllib.parse.urlparse(p["baseURL"]).port or 8080
        except Exception:
            port = 8080
        if self.local_port and self.local_port != port:
            hub.run_cli("powershell.exe", ["-NoProfile", "-Command",
                                           f"Get-NetTCPConnection -LocalPort {self.local_port} -State Listen -ErrorAction SilentlyContinue | ForEach-Object {{ Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }}"],
                        timeout=30)
        family = alias if alias in hub.STRATA_FAMILIES else "qwen4-35b-a3b"
        model = mid if mid in hub.STRATA_FAMILIES.get(family, []) else hub.STRATA_FAMILIES[family][0]
        engine = name.replace(" ", "-").replace("(", "").replace(")", "")
        d = BASE / "launchers"
        d.mkdir(parents=True, exist_ok=True)
        ps1 = d / f"launch-{engine}.ps1"
        ps1.write_text(hub.launcher_ps1(engine, port, hub.local_launch_command(family, model, port),
                                        f"http://127.0.0.1:{port}/v1/models"), encoding="utf-8")
        subprocess.Popen(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps1)],
                         cwd=str(d), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.local_port = port
        self.l_status.config(text=f"서버 시작 중 — {name} / {alias} ({port})…", foreground="#b45309")
        base, key = p["baseURL"], hub.resolve_key(p.get("apiKey", ""))
        for _ in range(30):
            time.sleep(4)
            ok, info = hub.probe_models(base, key)
            if ok:
                self.set_active(f"local-{name}-{alias}", f"Local {name} / {alias}")
                self.l_status.config(text=f"서버: 로컬 엔진 연결됨 — {name} / {alias} ({base})", foreground="#1a7f37")
                return
        self.l_status.config(text=f"서버 시작 타임아웃 — {base} (launchers\\logs 확인)", foreground="#c0392b")

    def local_status(self):
        name = self.l_engine.get()
        providers, _ = hub.load_providers()
        p = providers.get(name)
        if not p:
            self.l_status.config(text=f"로컬 엔진 없음: {name}", foreground="#c0392b")
            return
        ok, info = hub.probe_models(p["baseURL"], hub.resolve_key(p.get("apiKey", "")))
        self.l_status.config(text=f"{name} {p['baseURL']} — {'✅ 응답' if ok else '❌ 응답 없음'} ({info})",
                             foreground="#1a7f37" if ok else "#c0392b")

    def stop_local(self):
        if self.local_port:
            hub.run_cli("powershell.exe", ["-NoProfile", "-Command",
                                           f"Get-NetTCPConnection -LocalPort {self.local_port} -State Listen -ErrorAction SilentlyContinue | ForEach-Object {{ Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }}"],
                        timeout=30)
        self.local_port = None
        self.l_status.config(text="서버: 중지됨 — 버튼을 누르면 해당 모델이 로드됩니다", foreground="#b45309")

    # -- stop all -------------------------------------------------------
    def stop_all(self):
        self.stop_local()
        self.active_key = None
        self.sel_label.config(text=self.t("selected_none"))
        self.srv_label.config(text=self.t("server_stopped"))


if __name__ == "__main__":
    Buttons().mainloop()
