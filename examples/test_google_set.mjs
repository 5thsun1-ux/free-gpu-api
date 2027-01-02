// Google-only end-to-end set: orchestrator -> worker -> verifier (via pool gateway).
const base = "http://127.0.0.1:8095/v1/chat/completions";

async function call(model, prompt, max = 300) {
  const t0 = Date.now();
  try {
    const r = await fetch(base, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ model, messages: [{ role: "user", content: prompt }], max_tokens: max, temperature: 0 }),
    });
    const j = await r.json().catch(() => ({}));
    const msg = j.choices?.[0]?.message?.content || j.error?.message || "";
    console.log(`\n=== ${model} | HTTP ${r.status} | ${((Date.now() - t0) / 1000).toFixed(1)}s ===`);
    console.log(msg.slice(0, 700));
    return msg;
  } catch (e) {
    console.log(`\n=== ${model} | ERR ${e.name} ${e.message}`);
    return "";
  }
}

// 1) 오케스트레이션 (Gemini Flash 7 -> Flash-Lite)
const plan = await call(
  "orchestrator",
  "다음 작업을 단계별로 나눠 간결히 계획해라: '17 곱하기 24의 답을 구하고, 그 답이 맞는지 검증하라'. 각 단계마다 어떤 워커(언어모델/검증자)가 맡을지 포함하라.",
  300
);
// 2) 언어모델 (Flash-Lite 4 -> Gemma 31b/26b -> 임대 -> 로컬)
const answer = await call("worker", "17 곱하기 24를 계산해서 답만 한 줄로 알려라.", 80);
// 3) 독립 검증 (Flash-Lite -> Gemma -> 임대 -> DeepSeek -> 로컬)
await call(
  "verifier",
  `다음 답이 맞는지 검증하라. 판정(일치/불일치)과 근거를 간결히 답하라.\n질문: 17 곱하기 24\n답: ${answer.trim() || "(워커 응답 없음)"}`,
  200
);
