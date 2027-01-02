#!/usr/bin/env python3
"""Sync the distribution (this repo) into the personal work copy, then
re-apply the personal-only DeepSeek web-bypass overlay.

Distribution (this repo, pushed to GitHub): NO DeepSeek web bypass.
Personal (../free-gpu-tool, local only, not a git repo): distribution +
deepseek-web overlay (ds-free-api on 18081, dashboard DeepSeek web card,
launcher web-chat buttons, pool_config deepseek-web upstream + chain tails).

Run from the repo root:

    python tools\\sync_personal.py

The overlay is stored as a patch generated from the two commits that
bracket the removal (distribution HEAD 923e726 -> personal base d927915):

    git diff 923e726 d927915 -- tools/pool_config.json tools/pool_dashboard.py \\
        tools/api_buttons.py tools/free_api_hub.py tools/pool_gateway.py \\
        > ../free-gpu-tool/personal-deepseek-web.patch

If the patch no longer applies after distribution changes, regenerate it
with the new distribution HEAD and the same personal base commit, then
re-run this script. Never copy files back from ../free-gpu-tool into here.
"""
import json
import py_compile
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
WORK = REPO.parent / "free-gpu-tool"
PATCH = WORK / "personal-deepseek-web.patch"
FILES = ["pool_config.json", "pool_dashboard.py", "api_buttons.py",
         "free_api_hub.py", "pool_gateway.py"]


def main() -> int:
    if not PATCH.exists():
        print(f"overlay patch missing: {PATCH}")
        return 1
    for name in FILES:
        src, dst = REPO / "tools" / name, WORK / name
        shutil.copy2(src, dst)
        print(f"copied {name}")
    # Patch paths are a/tools/<name>; -p2 strips "a/tools" so they land
    # flat in the personal work copy.
    r = subprocess.run(["git", "apply", "-p2", str(PATCH)],
                       cwd=WORK, capture_output=True, text=True)
    if r.returncode != 0:
        print("PATCH FAILED - regenerate it against the new distribution HEAD:")
        print(r.stdout, r.stderr)
        return 1
    print("overlay applied:", PATCH.name)
    for name in FILES:
        py_compile.compile(str(WORK / name), doraise=True)
    personal = json.load(open(WORK / "pool_config.json", encoding="utf-8"))
    distro = json.load(open(REPO / "tools" / "pool_config.json", encoding="utf-8"))
    assert "deepseek-web" in personal["upstreams"], "personal overlay missing deepseek-web"
    assert "deepseek-web" not in distro["upstreams"], "distribution leaked deepseek-web!"
    print(f"personal worker tail: {personal['routes']['worker']['chain'][-3:]}")
    print("OK: personal has deepseek-web, distribution does not.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
