# Local AI Agent Guide

A general, hardware-first agent instruction manual for setting up **local AI on your
own PC**: detect the hardware (CPU ISA, GPU, driver/toolkit), pick an engine and
model that actually fit this machine's memory tiers, audit the supply chain before
downloading anything, install, benchmark, and register the model in OpenCode.

- The model is **not fixed**. Candidates come from each repository's current README
  at runtime; the fit rules (G1/G2/G3/U memory tiers) decide what lands on the PC.
- Engines covered: Basalt family (RTX 30+), Strata family (Strata / PolyStrata /
  4gbVramStrata), and an autonomous path (e.g., llama.cpp Vulkan) for unsupported
  hardware.
- Includes a supply-chain audit protocol: pre-flight model repository checks
  (Appendix P1) and post-download file forensics (Appendix P2), with known-malicious
  IoC lists (Mir2k, timdedid, AmbreAi, etc.).

## Languages

| Language | File |
|---|---|
| English | [`LOCAL_AI_AGENT_GUIDE.md`](LOCAL_AI_AGENT_GUIDE.md) |
| 한국어 | [`LOCAL_AI_AGENT_GUIDE.ko.md`](LOCAL_AI_AGENT_GUIDE.ko.md) |
| 日本語 | [`LOCAL_AI_AGENT_GUIDE.ja.md`](LOCAL_AI_AGENT_GUIDE.ja.md) |
| 繁體中文 | [`LOCAL_AI_AGENT_GUIDE.zh-TW.md`](LOCAL_AI_AGENT_GUIDE.zh-TW.md) |
| 简体中文 | [`LOCAL_AI_AGENT_GUIDE.zh-CN.md`](LOCAL_AI_AGENT_GUIDE.zh-CN.md) |

> The Korean file is the original v2 (2026-12-25); the other four are faithful
> translations. Commands, URLs, IoC lists, hashes, regex patterns, and measured
> numbers are kept identical across languages. Where a translation differs from the
> original, the original (Korean) prevails.

## How to use

Paste the guide (in your language) into an AI agent session and let it work through
the chapters in order. The agent must stop only at the **Chapter 4 confirmation
gate**; everything before it is read-only detection and auditing, and everything
after it happens only after user approval.

## Related

- Free-GPU (Kaggle / Colab) Strata 256K guides: [`../docs/`](../docs/)
- Kernels and Colab scripts: [`../kernels/`](../kernels/), [`../colab/`](../colab/)
