# Personal vs distribution — two maintained versions

**English** | [한국어](PERSONAL.ko.md)

This repository is the **distribution** version, pushed to GitHub. It has
**no DeepSeek web-chat bypass** (no `ds-free-api`, no `deepseek-web` upstream,
no 18081 server), because the free APIs are enough and the bypass carries
terms / blocking risk.

The **personal** version lives in the sibling work copy
`../free-gpu-tool/` (not a git repo, never pushed). It is the distribution
plus one overlay: the DeepSeek web bypass, kept for local use only.

## How they are kept in sync

1. Edit and commit in **this repo** (distribution).
2. Run `python tools\sync_personal.py` from the repo root. It copies the five
   shared files (`pool_config.json`, `pool_dashboard.py`, `api_buttons.py`,
   `free_api_hub.py`, `pool_gateway.py`) into `../free-gpu-tool/` and then
   applies `../free-gpu-tool/personal-deepseek-web.patch` (the overlay),
   verifying the personal copy has `deepseek-web` and the repo does not.
3. If the overlay patch no longer applies after distribution changes,
   regenerate it from the distribution HEAD and the personal base commit:

   ```powershell
   git diff <distribution-HEAD> d927915 -- tools/pool_config.json `
       tools/pool_dashboard.py tools/api_buttons.py tools/free_api_hub.py `
       tools/pool_gateway.py > ..\free-gpu-tool\personal-deepseek-web.patch
   ```

   (Write it byte-exact, e.g. with Python — PowerShell `>` writes UTF-16.)

## Rules

- Never copy files back from `../free-gpu-tool/` into this repo.
- Never `git push` from `../free-gpu-tool/` (it is not a repo, by design).
- The personal overlay patch itself is local-only and not committed.
