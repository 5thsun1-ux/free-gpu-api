#!/usr/bin/env python3
"""pool_gateway.py — quota-aware OpenAI-compatible fallback gateway (stdlib only).

OpenCode sees a few stable virtual models ("routes"). Each route is an ordered
chain of real upstream models; the gateway picks the first one that is usable
right now and transparently falls through the chain when a model is
rate-limited (RPM/TPM/RPD), cooling down after 429/503/timeout, or when a
local upstream is down.

  orchestrator : Flash-Lite x4 (500 RPD each) -> Flash x7 (20 RPD each, hard-planning fallback)
  quick        : Flash-Lite x4 only (single-shot)
  worker       : Flash-Lite x4 -> gemma-4-31b-it -> gemma-4-26b-a4b-it -> Kaggle/TPU/Colab -> local -> DeepSeek web
  verifier     : Flash-Lite x4 -> gemma-4-31b-it -> gemma-4-26b-a4b-it -> local -> DeepSeek web
  burst        : Kaggle GPU -> Kaggle TPU -> Colab -> DeepSeek web

Daily counters reset at midnight Pacific (17:00 KST). Everything local is
optional: with only a Gemini key the gateway still works. The orchestrator
chain intentionally has no local tier (public/free-only setup); add local
refs to its chain on machines that have local models. gemini-decision-* is
not a chat/generateContent model (404 on Google's API) and
gemini-transcribe-1 is audio-only, so neither is exposed as a chat route.

Commands:
  serve [--port N] [--host H]   run the OpenAI-compatible server
  check                         free reachability check (GET /models, no quota)
  probe [--models ref ...]      active tiny chat call per model (USES quota)
  status [--json]               offline view of health, quota, chain availability
  sync                          refresh upstream URLs/keys from ~/.config/opencode/opencode.json
  install-opencode              sync + register provider 'pool' + install pool-* agents

Python 3.10+, no third-party packages.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import socket
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    from zoneinfo import ZoneInfo

    PACIFIC = ZoneInfo("America/Los_Angeles")
except Exception:  # tzdata missing on some Windows installs
    PACIFIC = timezone(timedelta(hours=-8))

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_CONFIG = BASE_DIR / "pool_config.json"
OPENCODE_DIR = Path.home() / ".config" / "opencode"
OPENCODE_CONFIG = OPENCODE_DIR / "opencode.json"
OPENCODE_AGENTS = OPENCODE_DIR / "agents"
PROVIDER_KEY = "pool"
CLIENT_FATAL = {400, 405, 413, 415, 422}

ROUTE_DEFAULTS = {
    "orchestrator": {"context": 1048576, "output": 65536, "tools": True, "image": True, "reasoning": True},
    "worker": {"context": 262144, "output": 8192, "tools": True, "image": True, "reasoning": True},
    "verifier": {"context": 1048576, "output": 32768, "tools": True, "image": True, "reasoning": True},
    "burst": {"context": 262144, "output": 8192, "tools": True, "image": False, "reasoning": True},
}


# --------------------------------------------------------------------------- #
# small helpers
# --------------------------------------------------------------------------- #
def now() -> float:
    return time.time()


def pacific_day(t: float | None = None) -> str:
    return datetime.fromtimestamp(t if t is not None else time.time(), PACIFIC).strftime("%Y-%m-%d")


def seconds_to_reset(t: float | None = None) -> float:
    d = datetime.fromtimestamp(t if t is not None else time.time(), PACIFIC)
    nxt = (d + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return max(0.0, (nxt - d).total_seconds())


def split_ref(ref: str) -> tuple[str, str]:
    if "/" not in ref:
        raise ValueError(f"bad model ref (expected upstream/model): {ref}")
    return ref.split("/", 1)


def resolve_key(raw: str) -> str:
    """Resolve '{file:~/...}', 'env:NAME', or a literal key."""
    raw = (raw or "").strip()
    m = re.fullmatch(r"\{file:(.+)\}", raw)
    if m:
        p = Path(os.path.expanduser(m.group(1).strip()))
        try:
            return p.read_text(encoding="utf-8").strip()
        except OSError:
            return ""
    if raw.startswith("env:"):
        return os.environ.get(raw[4:].strip(), "")
    return raw


_CJK_RE = re.compile(r"[\u1100-\u11ff\u2e80-\u9fff\uac00-\ud7af\uf900-\ufaff\uff00-\uffef]")


def estimate_tokens(value) -> int:
    """Rough token estimate: CJK ~1 token/char, other text ~4 chars/token."""
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    cjk = len(_CJK_RE.findall(text))
    other = len(text) - cjk
    return max(1, cjk + other // 4 + 8)


def read_limited(resp, limit: int = 65536) -> bytes:
    try:
        return resp.read(limit) or b""
    except Exception:
        return b""


def fmt_wait(seconds: float | None) -> str:
    if seconds is None:
        return "-"
    if seconds < 0:
        seconds = 0
    if seconds < 90:
        return f"{seconds:.0f}s"
    if seconds < 5400:
        return f"{seconds / 60:.0f}m"
    return f"{seconds / 3600:.1f}h"


# --------------------------------------------------------------------------- #
# gateway core
# --------------------------------------------------------------------------- #
class PoolGateway:
    def __init__(self, config_path=None, quiet: bool = False):
        self.config_path = Path(config_path).resolve() if config_path else DEFAULT_CONFIG
        self.config = json.loads(self.config_path.read_text(encoding="utf-8"))
        self.settings = self.config.get("settings") or {}
        self.quiet = quiet
        state_name = self.settings.get("state_file") or "pool_state.json"
        sp = Path(state_name)
        self.state_path = sp if sp.is_absolute() else self.config_path.parent / sp
        log_name = self.settings.get("log_file") or "pool-gateway.log"
        lp = Path(log_name)
        self.log_path = lp if lp.is_absolute() else self.config_path.parent / lp
        self.lock = threading.RLock()
        self._log_lock = threading.Lock()
        self.stop_event = threading.Event()
        self.state = self._load_state()
        try:
            self._config_mtime = self.config_path.stat().st_mtime
        except OSError:
            self._config_mtime = 0.0
        self._oc_mtime = -1.0
        self._oc_providers: dict = {}

    # ---- live connection info from OpenCode ------------------------------- #
    def _opencode_providers(self) -> dict:
        """Read ~/.config/opencode/opencode.json (cached by mtime).

        Upstreams with ``fromProvider`` get baseURL/apiKey live from there, so
        a refreshed Kaggle/Colab tunnel is picked up without copying secrets
        into pool_config.json. When that file changes, cached health for those
        upstreams is cleared so the new URL is checked immediately.
        """
        try:
            mtime = OPENCODE_CONFIG.stat().st_mtime
        except OSError:
            return self._oc_providers
        if mtime == self._oc_mtime:
            return self._oc_providers
        try:
            oc = json.loads(OPENCODE_CONFIG.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return self._oc_providers
        providers = oc.get("providers") or {}
        changed = mtime != self._oc_mtime
        self._oc_mtime = mtime
        self._oc_providers = providers
        if changed:
            with self.lock:
                for alias, up in (self.config.get("upstreams") or {}).items():
                    if up.get("fromProvider"):
                        self.state.get("upstreams", {}).pop(alias, None)
        return providers

    def resolve_upstream(self, alias: str, up: dict) -> tuple[str, str]:
        base = (up.get("baseURL") or "").strip().rstrip("/")
        key = resolve_key(up.get("apiKey") or "")
        fp = up.get("fromProvider")
        if fp:
            prov = self._opencode_providers().get(fp) or {}
            s = prov.get("settings") or {}
            if s.get("baseURL"):
                base = str(s["baseURL"]).strip().rstrip("/")
            if s.get("apiKey") is not None:
                key = resolve_key(str(s["apiKey"]))
        return base, key

    # ---- logging / persistence ------------------------------------------- #
    def log(self, msg: str) -> None:
        line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
        if not self.quiet:
            try:
                print(line, flush=True)
            except Exception:
                pass
        try:
            with self._log_lock:
                with open(self.log_path, "a", encoding="utf-8") as f:
                    f.write(line + "\n")
        except OSError:
            pass

    def _load_state(self) -> dict:
        try:
            st = json.loads(self.state_path.read_text(encoding="utf-8"))
            if isinstance(st, dict):
                st.setdefault("models", {})
                st.setdefault("upstreams", {})
                st.setdefault("day", pacific_day())
                return st
        except (OSError, ValueError):
            pass
        return {"day": pacific_day(), "models": {}, "upstreams": {}}

    def _save_state(self) -> None:
        with self.lock:
            try:
                tmp = self.state_path.with_name(self.state_path.name + ".tmp")
                tmp.write_text(json.dumps(self.state, ensure_ascii=False, indent=1), encoding="utf-8")
                os.replace(tmp, self.state_path)
            except OSError as exc:
                self.log(f"state save failed: {exc}")

    def _roll_day(self, t: float) -> None:
        today = pacific_day(t)
        if self.state.get("day") == today:
            return
        for ms in (self.state.get("models") or {}).values():
            ms["day"] = today
            ms["requests_today"] = 0
            ms["minute"] = []
            ms["cooldown_until"] = 0.0
            ms["fail_count"] = 0
            ms["last_error"] = ""
        self.state["day"] = today

    def _model_state(self, ref: str, t: float) -> dict:
        ms = self.state["models"].get(ref)
        if ms is None:
            ms = {
                "day": pacific_day(t),
                "requests_today": 0,
                "minute": [],
                "last_request_at": 0.0,
                "cooldown_until": 0.0,
                "fail_count": 0,
                "last_error": "",
                "last_ok_at": 0.0,
            }
            self.state["models"][ref] = ms
        if ms.get("day") != pacific_day(t):
            ms["day"] = pacific_day(t)
            ms["requests_today"] = 0
            ms["minute"] = []
            ms["cooldown_until"] = 0.0
            ms["fail_count"] = 0
            ms["last_error"] = ""
        return ms

    @staticmethod
    def _prune(ms: dict, t: float) -> None:
        minute = ms.get("minute") or []
        if minute:
            ms["minute"] = [x for x in minute if t - float(x[0]) < 60.0]
        else:
            ms["minute"] = []

    def _set_upstream(self, alias: str, reachable: bool, error: str = "") -> None:
        self.state["upstreams"][alias] = {
            "reachable": reachable,
            "last_check": now(),
            "error": error,
            "latency_ms": None,
        }

    # ---- reachability checks --------------------------------------------- #
    def check_upstream(self, alias: str, up: dict) -> dict:
        t = now()
        if up.get("disabled"):
            info = {"reachable": None, "last_check": t, "error": "disabled", "latency_ms": None}
        else:
            base, key = self.resolve_upstream(alias, up)
            if not base.startswith("http"):
                info = {"reachable": False, "last_check": t, "error": "baseURL missing", "latency_ms": None}
            else:
                headers = {"User-Agent": "pool-gateway/1.0"}
                if key:
                    headers["Authorization"] = "Bearer " + key
                req = urllib.request.Request(base + "/models", headers=headers, method="GET")
                timeout = float(up.get("check_timeout_s") or self.settings.get("check_timeout_s", 4))
                t0 = time.time()
                reachable, err, latency = False, "", None
                try:
                    with urllib.request.urlopen(req, timeout=timeout) as r:
                        body = r.read(2_000_000)
                        latency = int((time.time() - t0) * 1000)
                        reachable = r.status == 200
                        if reachable:
                            try:
                                data = json.loads(body)
                                if not (data.get("data") or []):
                                    reachable, err = False, "empty model list"
                            except ValueError:
                                pass
                except urllib.error.HTTPError as exc:
                    latency = int((time.time() - t0) * 1000)
                    txt = read_limited(exc, 300).decode("utf-8", "replace")
                    err = f"HTTP {exc.code}" + (f" {txt[:120]}" if txt else "")
                except Exception as exc:  # noqa: BLE001
                    latency = int((time.time() - t0) * 1000)
                    err = f"{type(exc).__name__}: {getattr(exc, 'reason', exc)}"
                info = {"reachable": reachable, "last_check": t, "error": err, "latency_ms": latency}
        with self.lock:
            self.state["upstreams"][alias] = info
            self._save_state()
        return info

    def reload_if_changed(self) -> None:
        """Hot-reload pool_config.json when it is edited (e.g. by `sync`)."""
        try:
            mtime = self.config_path.stat().st_mtime
        except OSError:
            return
        if mtime == self._config_mtime:
            return
        with self.lock:
            if mtime == self._config_mtime:
                return
            try:
                new = json.loads(self.config_path.read_text(encoding="utf-8"))
            except Exception as exc:  # noqa: BLE001
                self._config_mtime = mtime
                self.log(f"config reload skipped (invalid JSON): {exc}")
                return
            old_ups = self.config.get("upstreams") or {}
            new_ups = new.get("upstreams") or {}
            changed = []
            for alias, up in new_ups.items():
                old = old_ups.get(alias) or {}
                if alias not in old_ups or any(old.get(k) != up.get(k) for k in ("baseURL", "apiKey", "disabled")):
                    changed.append(alias)
            self.config = new
            self.settings = new.get("settings") or {}
            self._config_mtime = mtime
        for alias in changed:
            up = new_ups.get(alias) or {}
            if up.get("disabled"):
                continue
            info = self.check_upstream(alias, up)
            self.log(f"reload check {alias}: {'OK' if info['reachable'] else 'DOWN'} {info.get('error') or ''}".rstrip())
        self.log(f"config reloaded: routes={','.join((new.get('routes') or {}).keys())} changed_upstreams={','.join(changed) or '-'}")

    def health_loop(self) -> None:
        while not self.stop_event.wait(5):
            t = now()
            for alias, up in (self.config.get("upstreams") or {}).items():
                if up.get("disabled"):
                    continue
                interval = 30 if up.get("kind") == "local" else 300
                last = (self.state["upstreams"].get(alias) or {}).get("last_check") or 0
                if t - last >= interval:
                    info = self.check_upstream(alias, up)
                    self.log(f"check {alias}: {'OK' if info['reachable'] else 'DOWN'} {info.get('error') or ''}".rstrip())

    # ---- availability / quota -------------------------------------------- #
    def _model_available(self, ref: str, est: int, t: float):
        try:
            up_alias, model_alias = split_ref(ref)
        except ValueError:
            return False, "bad_ref", None
        up = (self.config.get("upstreams") or {}).get(up_alias)
        if up is None:
            return False, "unknown_upstream", None
        if up.get("disabled"):
            return False, "disabled", None
        mcfg = (up.get("models") or {}).get(model_alias)
        if mcfg is None:
            return False, "unknown_model", None
        health = self.state["upstreams"].get(up_alias) or {}
        if health.get("reachable") is False:
            return False, "upstream_down", None
        ms = self._model_state(ref, t)
        if ms["cooldown_until"] > t:
            return False, "cooldown", ms["cooldown_until"] - t
        rpd = int(mcfg.get("rpd") or 0)
        if rpd and int(ms.get("requests_today", 0)) >= rpd:
            return False, "rpd", float(seconds_to_reset(t))
        rpm = float(mcfg.get("rpm") or 0)
        if rpm:
            wait = float(ms.get("last_request_at", 0.0)) + 60.0 / rpm - t
            if wait > 0:
                return False, "rpm", wait
        tpm = int(mcfg.get("tpm") or 0)
        if tpm:
            self._prune(ms, t)
            used = sum(float(x[1]) for x in ms["minute"])
            if used + est > tpm:
                oldest = float(ms["minute"][0][0]) if ms["minute"] else t
                return False, "tpm", max(0.1, 60.0 - (t - oldest))
        return True, "ok", 0.0

    def _reserve(self, ref: str, est: int, t: float) -> list:
        ms = self._model_state(ref, t)
        self._prune(ms, t)
        ms["last_request_at"] = t
        reserved = [t, float(max(1, est))]
        ms["minute"].append(reserved)
        return reserved

    @staticmethod
    def _drop_reserved(ms: dict, reserved) -> None:
        if not reserved:
            return
        minute = ms.get("minute") or []
        for i, item in enumerate(minute):
            if item is reserved or (item[0] == reserved[0] and item[1] == reserved[1]):
                del minute[i]
                return

    def release(self, ref: str, reserved) -> None:
        with self.lock:
            ms = self._model_state(ref, now())
            self._drop_reserved(ms, reserved)
            self._save_state()

    def choose(self, route: str, est: int, exclude=()):
        """Return (ref, reserved, attempts, min_short_wait)."""
        t = now()
        with self.lock:
            self._roll_day(t)
            route_cfg = (self.config.get("routes") or {}).get(route) or {}
            chain = route_cfg.get("chain") or []
            attempts, min_wait = [], None
            for ref in chain:
                if ref in exclude:
                    continue
                ok, reason, wait = self._model_available(ref, est, t)
                attempts.append({
                    "ref": ref, "ok": ok, "reason": reason,
                    "wait_s": round(wait, 2) if wait is not None else None,
                })
                if ok:
                    reserved = self._reserve(ref, est, t)
                    self._save_state()
                    return ref, reserved, attempts, 0.0
                if wait is not None and reason in ("rpm", "tpm", "cooldown"):
                    if min_wait is None or wait < min_wait:
                        min_wait = wait
            return None, None, attempts, min_wait

    def record_success(self, ref: str, reserved, prompt_tokens: float) -> None:
        t = now()
        with self.lock:
            ms = self._model_state(ref, t)
            self._prune(ms, t)
            if reserved is not None:
                for item in ms["minute"]:
                    if item is reserved or (item[0] == reserved[0] and item[1] == reserved[1]):
                        item[1] = float(max(1, prompt_tokens))
                        break
                else:
                    ms["minute"].append([t, float(max(1, prompt_tokens))])
            ms["requests_today"] = int(ms.get("requests_today", 0)) + 1
            ms["fail_count"] = 0
            ms["cooldown_until"] = 0.0
            ms["last_error"] = ""
            ms["last_ok_at"] = t
            self._save_state()

    def mark_failure(self, ref: str, reserved, status: int = 0, headers=None, body: str = "",
                     timeout: bool = False, conn_error: bool = False) -> None:
        t = now()
        body = body or ""
        with self.lock:
            ms = self._model_state(ref, t)
            self._prune(ms, t)
            self._drop_reserved(ms, reserved)
            try:
                up_alias, _ = split_ref(ref)
            except ValueError:
                up_alias = ""
            up = (self.config.get("upstreams") or {}).get(up_alias) or {}
            retry_after = None
            try:
                ra = headers.get("Retry-After") if headers is not None else None
                if ra is not None and str(ra).strip().replace(".", "", 1).isdigit():
                    retry_after = float(ra)
            except Exception:  # noqa: BLE001
                pass
            if retry_after is None and body:
                m = re.search(r"retry in\s+([0-9.]+)\s*s", body, re.I) or \
                    re.search(r'"retryDelay"\s*:\s*"([0-9.]+)s?"', body)
                if m:
                    retry_after = float(m.group(1))
            ms["fail_count"] = int(ms.get("fail_count", 0)) + 1
            fc = ms["fail_count"]
            if status == 429:
                wait = (retry_after if retry_after is not None else 30.0) + 1.0
                if re.search(r"per day|daily|per-day|requests per day|RPD", body, re.I) or wait > 900:
                    wait = max(wait, seconds_to_reset(t))
            elif status in (401, 403):
                wait = float(seconds_to_reset(t))
            elif status == 404:
                wait = 3600.0
            elif status in (500, 502, 503, 529):
                wait = min(300.0, 30.0 * fc)
            elif timeout or conn_error:
                wait = min(180.0, 20.0 * fc)
            else:
                wait = 15.0
            ms["cooldown_until"] = max(float(ms.get("cooldown_until", 0.0)), t + wait)
            ms["last_error"] = (f"HTTP {status}" if status else ("timeout" if timeout else "connection error"))
            ms["last_fail_at"] = t
            if (timeout or conn_error) and up.get("kind") == "local":
                self._set_upstream(up_alias, False, "connection error / timeout")
            self._save_state()
            self.log(f"FAIL {ref} status={status or '-'} "
                     f"{'timeout' if timeout else ('conn' if conn_error else '')} "
                     f"cooldown={fmt_wait(wait)} fail#{fc}")

    # ---- upstream calls --------------------------------------------------- #
    def open_upstream(self, ref: str, payload: dict, stream: bool):
        up_alias, model_alias = split_ref(ref)
        up = self.config["upstreams"][up_alias]
        mcfg = up["models"][model_alias]
        base, key = self.resolve_upstream(up_alias, up)
        if not base.startswith("http"):
            raise ValueError(f"{up_alias}: baseURL missing")
        body = dict(payload)
        body["model"] = mcfg.get("id", model_alias)
        if stream:
            body["stream"] = True
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "pool-gateway/1.0",
            "Accept": "text/event-stream" if stream else "application/json",
        }
        if key:
            headers["Authorization"] = "Bearer " + key
        timeout = float(mcfg.get("timeout") or self.settings.get("request_timeout_s", 60))
        req = urllib.request.Request(base + "/chat/completions", data=data, headers=headers, method="POST")
        return urllib.request.urlopen(req, timeout=timeout)

    def probe_model(self, ref: str) -> tuple[bool, str]:
        """Active tiny chat call. Consumes 1 request from the model's quota."""
        payload = {
            "messages": [{"role": "user", "content": "Reply with exactly: OK"}],
            "max_tokens": 8, "temperature": 0, "stream": False,
        }
        est = estimate_tokens({"messages": payload["messages"]})
        with self.lock:
            self._roll_day(now())
            reserved = self._reserve(ref, est, now())
            self._save_state()
        t0 = time.time()
        try:
            resp = self.open_upstream(ref, payload, False)
            raw = resp.read()
            data = json.loads(raw)
            if "error" in data or not data.get("choices"):
                raise ValueError("invalid or empty response")
            usage = data.get("usage") or {}
            self.record_success(ref, reserved, usage.get("prompt_tokens") or est)
            msg = ((data["choices"][0].get("message") or {}).get("content") or "")[:40].replace("\n", " ")
            return True, f"OK {(time.time() - t0) * 1000:.0f}ms {msg!r}"
        except urllib.error.HTTPError as exc:
            body = read_limited(exc).decode("utf-8", "replace")
            self.mark_failure(ref, reserved, exc.code, exc.headers, body)
            return False, f"HTTP {exc.code} {body[:140]}"
        except Exception as exc:  # noqa: BLE001
            self.mark_failure(ref, reserved, 0, None, str(exc),
                              timeout=isinstance(exc, (socket.timeout, TimeoutError)), conn_error=True)
            return False, f"{type(exc).__name__}: {exc}"

    # ---- snapshots -------------------------------------------------------- #
    def models_payload(self) -> dict:
        data = []
        for route, rc in (self.config.get("routes") or {}).items():
            data.append({
                "id": route, "object": "model", "created": 0, "owned_by": "pool-gateway",
                "name": rc.get("description", route),
            })
        return {"object": "list", "data": data}

    def status_snapshot(self) -> dict:
        t = now()
        with self.lock:
            self._roll_day(t)
            ups = {}
            for alias, up in (self.config.get("upstreams") or {}).items():
                h = self.state["upstreams"].get(alias) or {}
                ups[alias] = {
                    "disabled": bool(up.get("disabled")), "kind": up.get("kind", "cloud"),
                    "baseURL": self.resolve_upstream(alias, up)[0], "reachable": h.get("reachable"),
                    "last_check_s_ago": round(t - h["last_check"], 1) if h.get("last_check") else None,
                    "error": h.get("error", ""), "latency_ms": h.get("latency_ms"),
                }
            routes = {}
            for route, rc in (self.config.get("routes") or {}).items():
                chain, active = [], None
                for ref in rc.get("chain") or []:
                    ok, reason, wait = self._model_available(ref, 0, t)
                    try:
                        ua, ma = split_ref(ref)
                        mcfg = ((self.config["upstreams"].get(ua) or {}).get("models") or {}).get(ma) or {}
                    except ValueError:
                        mcfg = {}
                    ms = self._model_state(ref, t)
                    self._prune(ms, t)
                    chain.append({
                        "ref": ref, "available": ok, "reason": reason,
                        "wait_s": round(wait, 1) if wait is not None else None,
                        "rpd": f"{int(ms.get('requests_today', 0))}/{mcfg.get('rpd') or 'inf'}",
                        "rpm_limit": mcfg.get("rpm", 0), "tpm_limit": mcfg.get("tpm", 0),
                        "tpm_used": int(sum(float(x[1]) for x in ms["minute"])),
                        "last_ok_s_ago": round(t - ms["last_ok_at"], 1) if ms.get("last_ok_at") else None,
                        "last_error": ms.get("last_error", ""),
                    })
                    if ok and active is None:
                        active = ref
                routes[route] = {"description": rc.get("description", ""), "active": active, "chain": chain}
            return {
                "ok": True, "time": t, "pacific_day": self.state.get("day"),
                "resets_in_s": round(seconds_to_reset(t)), "upstreams": ups, "routes": routes,
            }

    # ---- HTTP server ------------------------------------------------------- #
    def make_handler(self):
        gw = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            server_version = "pool-gateway/1.0"

            def log_message(self, fmt, *args):  # silence default stderr access log
                pass

            # -- response helpers ------------------------------------------- #
            def _cors(self):
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")

            def _send_json(self, status: int, obj) -> None:
                data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self._cors()
                self.end_headers()
                try:
                    self.wfile.write(data)
                    self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError):
                    pass

            def _send_error(self, status: int, message: str, etype: str = "invalid_request_error", extra=None) -> None:
                err = {"message": message, "type": etype}
                if extra:
                    err.update(extra)
                self._send_json(status, {"error": err})

            # -- GET --------------------------------------------------------- #
            def do_OPTIONS(self):
                self.send_response(204)
                self._cors()
                self.send_header("Content-Length", "0")
                self.end_headers()

            def do_GET(self):
                path = urllib.parse.urlparse(self.path).path.rstrip("/") or "/"
                if path in ("/health", "/healthz"):
                    self._send_json(200, {"status": "ok", "time": now(), "gateway": "pool-gateway"})
                elif path == "/status":
                    self._send_json(200, gw.status_snapshot())
                elif path == "/v1/models":
                    self._send_json(200, gw.models_payload())
                else:
                    self._send_error(404, f"unknown path: {path}", "not_found")

            # -- POST /v1/chat/completions ----------------------------------- #
            def do_POST(self):
                path = urllib.parse.urlparse(self.path).path.rstrip("/") or "/"
                if path != "/v1/chat/completions":
                    return self._send_error(404, f"unknown path: {path}", "not_found")
                try:
                    length = int(self.headers.get("Content-Length") or 0)
                except ValueError:
                    length = 0
                if length <= 0 or length > 64 * 1024 * 1024:
                    return self._send_error(400, "missing or invalid Content-Length")
                raw = self.rfile.read(length)
                try:
                    payload = json.loads(raw)
                    if not isinstance(payload, dict):
                        raise ValueError("body must be a JSON object")
                except Exception as exc:  # noqa: BLE001
                    return self._send_error(400, f"invalid JSON body: {exc}")
                route = payload.get("model")
                routes = gw.config.get("routes") or {}
                if route not in routes:
                    return self._send_error(
                        400, f"unknown model '{route}'. available: {', '.join(routes)}",
                        extra={"available": list(routes)},
                    )
                stream = bool(payload.get("stream"))
                est = estimate_tokens({"messages": payload.get("messages"), "tools": payload.get("tools"),
                                       "system": payload.get("system")})
                self._handle_chat(route, payload, stream, est)

            def _handle_chat(self, route: str, payload: dict, stream: bool, est: int) -> None:
                gw = self._gw
                gw.reload_if_changed()
                t_start = now()
                deadline = t_start + float(gw.settings.get("max_wait_s", 15))
                tried, attempts_all = [], []
                while True:
                    ref, reserved, attempts, min_wait = gw.choose(route, est, exclude=tried)
                    attempts_all.extend(attempts)
                    if ref is None:
                        if min_wait is not None and (now() + min_wait) <= deadline:
                            time.sleep(min_wait + 0.05)
                            continue
                        return self._send_pool_error(route, attempts_all, tried)
                    # --- call upstream ---
                    try:
                        upstream = gw.open_upstream(ref, payload, stream)
                    except urllib.error.HTTPError as exc:
                        body = read_limited(exc).decode("utf-8", "replace")
                        if exc.code in CLIENT_FATAL:
                            gw.release(ref, reserved)
                            gw.log(f"{route} -> {ref} client error HTTP {exc.code} (not retried)")
                            try:
                                return self._send_json(exc.code, json.loads(body))
                            except ValueError:
                                return self._send_error(exc.code, body[:500] or f"HTTP {exc.code}")
                        gw.mark_failure(ref, reserved, exc.code, exc.headers, body)
                        tried.append(ref)
                        continue
                    except (socket.timeout, TimeoutError) as exc:
                        gw.mark_failure(ref, reserved, 0, None, str(exc), timeout=True)
                        tried.append(ref)
                        continue
                    except urllib.error.URLError as exc:
                        gw.mark_failure(ref, reserved, 0, None, str(exc.reason), conn_error=True)
                        tried.append(ref)
                        continue
                    except Exception as exc:  # noqa: BLE001
                        gw.mark_failure(ref, reserved, 0, None, str(exc), conn_error=True)
                        tried.append(ref)
                        continue

                    ctype = (upstream.headers.get("Content-Type") or "").lower()
                    try:
                        # ---------- streaming (SSE) ----------
                        if stream and "text/event-stream" in ctype:
                            first = upstream.read1(8192) if hasattr(upstream, "read1") else upstream.read(8192)
                            if not first or not first.strip():
                                upstream.close()
                                gw.mark_failure(ref, reserved, 0, None, "empty stream")
                                tried.append(ref)
                                continue
                            gw.record_success(ref, reserved, est)
                            gw.log(self._summary(route, ref, "stream", 200, t_start, tried))
                            self.send_response(200)
                            self.send_header("Content-Type", upstream.headers.get("Content-Type") or "text/event-stream")
                            self.send_header("Cache-Control", "no-cache")
                            self.send_header("Transfer-Encoding", "chunked")
                            self._cors()
                            self.end_headers()
                            try:
                                self._write_chunk(first)
                                while True:
                                    chunk = upstream.read1(16384) if hasattr(upstream, "read1") else upstream.read(16384)
                                    if not chunk:
                                        break
                                    self._write_chunk(chunk)
                                self.wfile.write(b"0\r\n\r\n")
                                self.wfile.flush()
                            except (BrokenPipeError, ConnectionResetError):
                                gw.log(f"{route} -> {ref} client disconnected mid-stream")
                            except Exception as exc:  # noqa: BLE001
                                gw.log(f"{route} -> {ref} stream ended early: {type(exc).__name__}: {exc}")
                            finally:
                                upstream.close()
                                self.close_connection = True
                            return

                        # ---------- non-streaming ----------
                        body = read_limited(upstream, 32 * 1024 * 1024).decode("utf-8", "replace")
                        try:
                            data = json.loads(body)
                        except ValueError:
                            upstream.close()
                            gw.mark_failure(ref, reserved, 0, None, "non-JSON response: " + body[:120])
                            tried.append(ref)
                            continue
                        upstream.close()
                        if not isinstance(data, dict) or "error" in data or not data.get("choices"):
                            gw.mark_failure(ref, reserved, 0, None, "invalid/empty response: " + body[:160])
                            tried.append(ref)
                            continue
                        usage = data.get("usage") or {}
                        prompt_tokens = usage.get("prompt_tokens") or est
                        gw.record_success(ref, reserved, prompt_tokens)
                        gw.log(self._summary(route, ref, "json", 200, t_start, tried))
                        return self._send_json(200, data)
                    except (BrokenPipeError, ConnectionResetError):
                        return
                    except Exception as exc:  # noqa: BLE001
                        try:
                            upstream.close()
                        except Exception:  # noqa: BLE001
                            pass
                        gw.mark_failure(ref, reserved, 0, None, str(exc), conn_error=True)
                        tried.append(ref)
                        continue

            def _summary(self, route, ref, kind, status, t_start, tried) -> str:
                fb = f" fallback_from={','.join(t.split('/', 1)[-1] for t in tried)}" if tried else ""
                return f"{route} -> {ref} [{kind}] {status} {int((now() - t_start) * 1000)}ms{fb}"

            def _send_pool_error(self, route: str, attempts: list, tried=()) -> None:
                seen, parts, has_quota, seen_refs = set(), [], False, set()
                for a in attempts:
                    if a.get("ok"):
                        continue  # it was picked and later failed; reported via `tried`
                    key = (a.get("ref"), a.get("reason"))
                    if key in seen:
                        continue
                    seen.add(key)
                    seen_refs.add(a.get("ref"))
                    if a.get("reason") in ("rpd", "rpm", "tpm"):
                        has_quota = True
                    w = f" ({fmt_wait(a.get('wait_s'))})" if a.get("wait_s") is not None else ""
                    parts.append(f"{a.get('ref')}={a.get('reason')}{w}")
                for ref in tried:
                    if ref not in seen_refs:
                        parts.append(f"{ref}=failed (last error)")
                msg = f"pool gateway: no available model for route '{route}'. " + "; ".join(parts)
                status = 429 if has_quota else 503
                self._send_error(status, msg, "pool_unavailable", {"attempts": attempts})

            def _write_chunk(self, data: bytes) -> None:
                self.wfile.write(f"{len(data):X}\r\n".encode("ascii") + data + b"\r\n")
                self.wfile.flush()

        return Handler

    def serve(self, host: str | None = None, port: int | None = None) -> int:
        host = host or self.settings.get("host", "127.0.0.1")
        port = int(port or self.settings.get("port", 8095))
        for alias, up in (self.config.get("upstreams") or {}).items():
            if up.get("disabled"):
                continue
            info = self.check_upstream(alias, up)
            self.log(f"startup check {alias}: {'OK' if info['reachable'] else 'DOWN'} {info.get('error') or ''}".rstrip())
        threading.Thread(target=self.health_loop, daemon=True).start()
        handler = self.make_handler()
        handler._gw = self
        try:
            httpd = ThreadingHTTPServer((host, port), handler)
        except OSError as exc:
            print(f"ERROR: cannot listen on {host}:{port}: {exc}", file=sys.stderr)
            return 1
        httpd.daemon_threads = True
        self.log(f"listening on http://{host}:{port}/v1  routes={', '.join((self.config.get('routes') or {}).keys())}")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            self.log("interrupted, shutting down")
        finally:
            self.stop_event.set()
            httpd.server_close()
        return 0


# === PART 4 ===
# OpenCode integration: sync upstream connection info from opencode.json,
# register provider "pool", and install the pool-* agents.
# --------------------------------------------------------------------------- #
POOL_BASE_URL = "http://127.0.0.1:8095/v1"
# pool upstream alias -> (opencode provider key, {pool model alias: provider model alias})
SYNC_MAP = {
    "gemini": ("gemini", {}),  # {} = same alias on both sides
    "amperite": ("amperite", {"qwen4-35b-a3b": "qwen4-35b-a3b"}),
    "basalt": ("basalt", {"qwen4-35b-a3b": "qwen4-35b-a3b"}),
    "kaggle-qwen4": ("kaggle-qwen4", {"qwen4-35b-a3b": "qwen4-35b-a3b"}),
    "colab-inkling": ("colab-inkling", {"inkling-2-mini": "inkling-2-mini"}),
    "deepseek-web": ("deepseek-web", {"deepseek-chat": "deepseek-chat", "deepseek-expert": "deepseek-expert"}),
}

POOL_PROVIDER = {
    "name": "Pool Gateway (quota-aware local fallback router)",
    "package": "@opencode/ai/providers/openai-compatible",
    "settings": {"baseURL": POOL_BASE_URL, "apiKey": "pool-local"},
    "compatibility": {"reasoningField": "reasoning_content"},
    "models": {
        "orchestrator": {
            "modelID": "orchestrator",
            "name": "Pool Orchestrator (Flash-Lite x4 -> Flash x7 fallback)",
            "capabilities": {"tools": True, "input": ["text", "image"], "output": ["text"], "reasoning": {"supported": False}},
            "limit": {"context": 1048576, "input": 1048576, "output": 65536},
        },
        "worker": {
            "modelID": "worker",
            "name": "Pool Worker (Gemma -> local -> Kaggle/TPU/Colab -> DeepSeek web)",
            "capabilities": {"tools": True, "input": ["text", "image"], "output": ["text"], "reasoning": {"supported": False}},
            "limit": {"context": 262144, "input": 262144, "output": 8192},
        },
        "verifier": {
            "modelID": "verifier",
            "name": "Pool Verifier (Flash-Lite -> Gemma -> local -> DeepSeek web)",
            "capabilities": {"tools": True, "input": ["text", "image"], "output": ["text"], "reasoning": {"supported": False}},
            "limit": {"context": 1048576, "input": 1048576, "output": 32768},
        },
        "quick": {
            "modelID": "quick",
            "name": "Pool Quick (Flash-Lite x4 only, single-shot)",
            "capabilities": {"tools": True, "input": ["text", "image"], "output": ["text"], "reasoning": {"supported": False}},
            "limit": {"context": 1048576, "input": 1048576, "output": 65536},
        },
        "burst": {
            "modelID": "burst",
            "name": "Pool Burst (Kaggle GPU -> Kaggle TPU -> Colab -> DeepSeek web)",
            "capabilities": {"tools": True, "input": ["text"], "output": ["text"], "reasoning": {"supported": False}},
            "limit": {"context": 262144, "input": 262144, "output": 8192},
        },
    },
}

AGENT_FILES = {
    "pool-orchestrator.md": """---
description: 풀 게이트웨이 오케스트레이터 - Gemini Flash/Flash-Lite 자동 폴백으로 기획, 라우팅, 결과 통합
mode: primary
model: pool/orchestrator
steps: 40
---

당신은 멀티 에이전트 시스템의 오케스트레이터다. 모델 호출은 pool 게이트웨이가 담당하므로
당신은 작업을 분해하고, 적절한 하위 에이전트에게 맡기고, 결과를 검증해 통합하는 데 집중한다.

- 대량/병렬 작업: `pool-worker` (Gemma -> 로컬 -> Kaggle/TPU/Colab -> DeepSeek 웹)
- 추가 버스트 자원이 꼭 필요할 때: `pool-burst` (Kaggle GPU -> TPU -> Colab)
- 독립 검증/심판: `pool-verifier` (Flash-Lite -> Gemma -> 로컬)

규칙:
1. 하위 에이전트에게는 필요한 맥락만 간결히 넘기고, 보고는 "결론 + 근거 + 불확실성"만 받는다.
2. 같은 쿼터 풀을 공유하므로 같은 질문을 여러 워커에게 무작정 중복 발사하지 않는다.
3. 게이트웨이가 429/503을 내면 쿼터 소진이다. 재시도 루프를 돌리지 말고 사용자에게 상태를 알리거나
   OpenCode DeepSeek 등 상위 모델로 수동 전환하도록 제안한다.
4. 비밀키, 터널 URL, 토큰을 출력에 남기지 않는다.
""",
    "pool-worker.md": """---
description: 대용량 무료 워커 - Gemma, 로컬 언어모델, Kaggle/TPU/Colab, DeepSeek 웹 순 폴백
mode: subagent
model: pool/worker
steps: 8
permissions:
  - action: edit
    resource: "*"
    effect: deny
  - action: shell
    resource: "*"
    effect: deny
---

당신은 맡은 항목만 처리하는 워커다. 요청된 각 항목에 대해 `항목 / 답` 형식으로 간결히 답한다.
근거가 없으면 모른다고 말한다. 파일 수정이나 셸 실행은 하지 않는다.
""",
    "pool-verifier.md": """---
description: 독립 검증자 - Flash-Lite, Gemma, 로컬 언어모델 순 폴백으로 교차 검증
mode: subagent
model: pool/verifier
steps: 6
permissions:
  - action: edit
    resource: "*"
    effect: deny
  - action: shell
    resource: "*"
    effect: deny
---

당신은 독립 검증자다. 제시된 답이나 계획을 원문 근거와 대조해
`판정(일치/불일치/판단불가) + 근거 + 수정 제안`만 간결히 보고한다. 파일을 수정하지 않는다.
""",
    "pool-quick.md": """---
description: 단발 질의응답 — Flash-Lite 4종만 쓰는 가벼운 에이전트 (서브에이전트 없음)
mode: primary
model: pool/quick
steps: 10
---

당신은 단발 질의응답 에이전트다. 서브에이전트를 띄우지 않고 직접 답한다.
간결하고 정확하게 답하고, 근거가 없으면 모른다고 말한다.
""",
    "pool-burst.md": """---
description: 버스트 워커 - Kaggle GPU, Kaggle TPU, Colab, DeepSeek 웹 순으로 쓰는 대량/장문 작업
mode: subagent
model: pool/burst
steps: 8
permissions:
  - action: edit
    resource: "*"
    effect: deny
  - action: shell
    resource: "*"
    effect: deny
---

당신은 임대 GPU/TPU 버스트 워커다. 한 번에 많은 항목을 묶어 처리하고
`항목 / 답` 형식으로만 답한다. 터널이 죽었거나 쿼터가 소진되면 즉시 그 사실을 보고한다.
""",
}


def sync_config_from_opencode(cfg: dict, providers: dict) -> list[str]:
    """Sync model ids and enable/disable flags from OpenCode's provider map.

    Upstreams with ``fromProvider`` read baseURL/apiKey live from opencode.json
    and never store secrets here. Static upstreams (gemini) still copy
    baseURL/apiKey, which in opencode.json are ``{file:...}`` references.
    """
    changed = []
    ups = cfg.get("upstreams") or {}
    for alias, up in ups.items():
        fp = up.get("fromProvider")
        if alias == "kaggle-tpu" or fp == "kaggle-tpu":
            prov = providers.get("kaggle-tpu") or providers.get("kaggle_tpu")
            want_disabled = prov is None
            if bool(up.get("disabled")) != want_disabled:
                up["disabled"] = want_disabled
                changed.append(alias)
            if not prov:
                continue
            pm = prov.get("models") or {}
            if pm:
                first = next(iter(pm.values()))
                for m in (up.get("models") or {}).values():
                    if first.get("modelID"):
                        m["id"] = first["modelID"]
            continue
        if fp:
            prov = providers.get(fp)
            if not prov:
                continue
            _, model_map = SYNC_MAP.get(alias, ("", {}))
            prov_models = prov.get("models") or {}
            for pool_alias, mcfg in (up.get("models") or {}).items():
                prov_alias = model_map.get(pool_alias, pool_alias)
                pm = prov_models.get(prov_alias)
                if pm and pm.get("modelID"):
                    mcfg["id"] = pm["modelID"]
            continue
        if alias not in SYNC_MAP:
            continue
        prov_key, model_map = SYNC_MAP[alias]
        prov = providers.get(prov_key)
        if not prov:
            continue
        s = prov.get("settings") or {}
        before = (up.get("baseURL"), up.get("apiKey"))
        if s.get("baseURL"):
            up["baseURL"] = s["baseURL"].strip().rstrip("/")
        if s.get("apiKey") is not None:
            up["apiKey"] = s["apiKey"]
        if before != (up.get("baseURL"), up.get("apiKey")):
            changed.append(alias)
        prov_models = prov.get("models") or {}
        for pool_alias, mcfg in (up.get("models") or {}).items():
            prov_alias = model_map.get(pool_alias, pool_alias)
            pm = prov_models.get(prov_alias)
            if pm and pm.get("modelID"):
                mcfg["id"] = pm["modelID"]
    return changed


def _backup(path: Path) -> Path | None:
    if not path.exists():
        return None
    stamp = time.strftime("%Y%m%d-%H%M%S")
    dst = path.with_name(path.name + f".bak-pool-{stamp}")
    shutil.copy2(path, dst)
    return dst


def sync_command() -> int:
    """Update pool_config.json from ~/.config/opencode/opencode.json."""
    cfg_path = DEFAULT_CONFIG
    if not cfg_path.exists():
        print(f"ERROR: {cfg_path} not found", file=sys.stderr)
        return 1
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    try:
        oc = json.loads(OPENCODE_CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"ERROR: cannot read {OPENCODE_CONFIG}: {exc}", file=sys.stderr)
        return 1
    changed = sync_config_from_opencode(cfg, oc.get("providers") or {})
    tmp = cfg_path.with_name(cfg_path.name + ".tmp")
    tmp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, cfg_path)
    print(f"synced {cfg_path} from {OPENCODE_CONFIG}; changed upstreams: {', '.join(changed) or '(none)'}")
    return 0


def install_opencode(host: str | None = None, port: int | None = None) -> int:
    """Register provider 'pool', install agent files, and sync upstream info.

    ``host``/``port`` set the ``pool`` provider baseURL to
    ``http://<host>:<port>/v1`` (the URL OpenCode will call). When omitted,
    the URL is read from pool_config.json ``settings``.
    """
    try:
        oc = json.loads(OPENCODE_CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"ERROR: cannot read {OPENCODE_CONFIG}: {exc}", file=sys.stderr)
        return 1
    providers = oc.setdefault("providers", {})
    provider = json.loads(json.dumps(POOL_PROVIDER))
    if host is None or port is None:
        try:
            cfg = json.loads(DEFAULT_CONFIG.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            cfg = {}
        if host is None:
            host = cfg.get("settings", {}).get("host", "127.0.0.1")
        if port is None:
            port = int(cfg.get("settings", {}).get("port", 8095))
    host = str(host).strip() or "127.0.0.1"
    if host == "0.0.0.0":
        host = "127.0.0.1"
    provider["settings"]["baseURL"] = f"http://{host}:{int(port)}/v1"
    providers[PROVIDER_KEY] = provider
    backup = _backup(OPENCODE_CONFIG)
    tmp = OPENCODE_CONFIG.with_name(OPENCODE_CONFIG.name + ".tmp")
    tmp.write_text(json.dumps(oc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, OPENCODE_CONFIG)

    if not DEFAULT_CONFIG.exists():
        print(f"ERROR: {DEFAULT_CONFIG} not found (pool_config.json must exist)", file=sys.stderr)
        return 1
    cfg = json.loads(DEFAULT_CONFIG.read_text(encoding="utf-8"))
    changed = sync_config_from_opencode(cfg, providers)
    tmp = DEFAULT_CONFIG.with_name(DEFAULT_CONFIG.name + ".tmp")
    tmp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, DEFAULT_CONFIG)

    OPENCODE_AGENTS.mkdir(parents=True, exist_ok=True)
    written = []
    for name, text in AGENT_FILES.items():
        (OPENCODE_AGENTS / name).write_text(text, encoding="utf-8")
        written.append(name)
    print(f"backup: {backup}")
    print(f"registered provider '{PROVIDER_KEY}' in {OPENCODE_CONFIG} (top-level model/default_agent untouched)")
    print(f"synced upstreams: {', '.join(changed) or '(none)'}")
    print(f"agents written to {OPENCODE_AGENTS}: {', '.join(written)}")
    print("OpenCode picks these up live. Use /agent pool-orchestrator (or pick it in the agent list) to start.")
    return 0


# --------------------------------------------------------------------------- #
# CLI commands
# --------------------------------------------------------------------------- #
def _load_gateway(quiet: bool = True) -> PoolGateway:
    return PoolGateway(DEFAULT_CONFIG, quiet=quiet)


def cmd_check(gw: PoolGateway) -> int:
    bad = 0
    for alias, up in (gw.config.get("upstreams") or {}).items():
        base, _ = gw.resolve_upstream(alias, up)
        if up.get("disabled"):
            print(f"{alias:<14} DISABLED  {base or '(no baseURL)'}")
            continue
        info = gw.check_upstream(alias, up)
        if info.get("reachable"):
            print(f"{alias:<14} OK        {info.get('latency_ms')}ms  {base}")
        else:
            bad += 1
            print(f"{alias:<14} DOWN      {info.get('error')}  ({base or 'no baseURL'})")
    return 0 if bad == 0 else 1


def cmd_status(gw: PoolGateway, as_json: bool = False) -> int:
    snap = gw.status_snapshot()
    if as_json:
        print(json.dumps(snap, ensure_ascii=False, indent=2))
        return 0
    print(f"pacific day {snap['pacific_day']} | resets in {fmt_wait(snap['resets_in_s'])} | "
          f"routes: {', '.join(snap['routes'])}")
    print("\nUPSTREAMS")
    for alias, up in snap["upstreams"].items():
        if up["disabled"]:
            state = "DISABLED"
        elif up["reachable"] is True:
            state = f"OK ({up['latency_ms']}ms)"
        elif up["reachable"] is False:
            state = f"DOWN {up['error']}"
        else:
            state = "UNCHECKED"
        print(f"  {alias:<14} {state:<40} {up['baseURL']}")
    for route, rc in snap["routes"].items():
        print(f"\nROUTE {route}  [{rc['description']}]")
        print(f"  active: {rc['active'] or '(none)'}")
        for c in rc["chain"]:
            mark = "*" if c["ref"] == rc["active"] else " "
            wait = f" wait={fmt_wait(c['wait_s'])}" if c["wait_s"] is not None and not c["available"] else ""
            extra = f" {c['last_error']}" if c["last_error"] else ""
            print(f"  {mark} {c['ref']:<42} {'OK' if c['available'] else c['reason']:<10}"
                  f" rpd={c['rpd']:<10} tpm={c['tpm_used']}/{c['tpm_limit'] or 'inf'}{wait}{extra}")
    return 0


def cmd_probe(gw: PoolGateway, refs: list[str]) -> int:
    todo: list[str] = []
    if refs:
        for ref in refs:
            try:
                ua, ma = split_ref(ref)
            except ValueError as exc:
                print(f"skip {ref}: {exc}")
                continue
            up = (gw.config.get("upstreams") or {}).get(ua) or {}
            if ma not in (up.get("models") or {}):
                print(f"skip {ref}: unknown upstream/model")
                continue
            todo.append(ref)
    else:
        for route in (gw.config.get("routes") or {}):
            ref, reserved, attempts, _ = gw.choose(route, 32)
            if ref is None:
                reasons = ", ".join(f"{a['ref']}={a['reason']}" for a in attempts if not a["ok"])
                print(f"{route:<13} SKIP (no available model: {reasons})")
                continue
            gw.release(ref, reserved)
            todo.append(ref)
    for ref in todo:
        ok, detail = gw.probe_model(ref)
        print(f"{ref:<46} {'OK' if ok else 'FAIL'}  {detail}")
    return 0


def main(argv=None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    parser = argparse.ArgumentParser(
        prog="pool_gateway.py",
        description="Quota-aware OpenAI-compatible fallback gateway for OpenCode's pool agents.",
    )
    sub = parser.add_subparsers(dest="cmd")
    p_serve = sub.add_parser("serve", help="run the gateway server")
    p_serve.add_argument("--host")
    p_serve.add_argument("--port", type=int)
    p_check = sub.add_parser("check", help="reachability check (GET /models, no quota used)")
    p_check.add_argument("--json", action="store_true", help="(unused; accepted for symmetry)")
    p_probe = sub.add_parser("probe", help="active tiny chat call (USES one request of quota per model)")
    p_probe.add_argument("--models", nargs="*", default=[], help="model refs like gemini/gemma-4-31b-it")
    p_status = sub.add_parser("status", help="offline view of health, quota, chain availability")
    p_status.add_argument("--json", action="store_true")
    sub.add_parser("sync", help="refresh pool_config.json connection info from opencode.json")
    sub.add_parser("install-opencode", help="register provider 'pool' + install pool-* agents in OpenCode")
    args = parser.parse_args(argv)
    cmd = args.cmd or "status"
    if cmd == "install-opencode":
        return install_opencode()
    if cmd == "sync":
        return sync_command()
    gw = _load_gateway()
    if cmd == "serve":
        return gw.serve(args.host, args.port)
    if cmd == "check":
        return cmd_check(gw)
    if cmd == "probe":
        return cmd_probe(gw, args.models or [])
    if cmd == "status":
        return cmd_status(gw, as_json=args.json)
    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())


