#!/usr/bin/env python3
"""Live relay for Agent Racing HQ.

Claude Code hooks POST their event JSON here (see send_event.py). The relay
trims each event to a few short fields, then streams it to any open Agent
Racing HQ page over Server-Sent Events. It also serves the page itself, so
the simplest setup is:

    python3 agent-team/live/relay.py
    # then open http://localhost:8787 in a browser on the same computer

Standard library only. It listens on 127.0.0.1, so nothing outside this
computer can reach it. Browser pages from other websites cannot read the
stream either: only the origins in ALLOWED_ORIGINS get CORS access.

Options:
    --port 8787        port to listen on (or env AGENT_HQ_PORT)
    --site DIR         folder to serve as the page (default: ../../agent-office)
"""
import argparse
import json
import os
import queue
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
DEFAULT_SITE = HERE.parent.parent / "agent-office"
ALLOWED_ORIGINS = {"https://aizzwan.github.io"}  # plus this relay's own localhost origins
MAX_BODY = 2_000_000
REPLAY = 40  # events of the current turn sent to a page that connects mid-turn

TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".css": "text/css; charset=utf-8", ".json": "application/json",
         ".webmanifest": "application/manifest+json", ".png": "image/png",
         ".svg": "image/svg+xml", ".txt": "text/plain; charset=utf-8", ".md": "text/plain; charset=utf-8"}

# --- event trimming ---------------------------------------------------------
SECRET = re.compile(r"(?i)(bearer\s+|token[=:]\s*|key[=:]\s*|password[=:]\s*|secret[=:]\s*)\S+|"
                    r"\b(sk-[A-Za-z0-9_-]{12,}|gh[pousr]_[A-Za-z0-9]{20,}|xox[abprs]-[A-Za-z0-9-]{10,}|"
                    r"\d{6,}:[A-Za-z0-9_-]{30,}|[A-Za-z0-9+/_-]{40,})\b")


def clip(v, n=120):
    s = " ".join(str(v).split())
    s = SECRET.sub(lambda m: (m.group(1) or "") + "•••", s)
    return s if len(s) <= n else s[: n - 1] + "…"


def tool_arg(name, inp):
    """One short, human-readable line describing a tool call."""
    if not isinstance(inp, dict):
        return clip(inp or "")
    if name in ("Agent", "Task"):
        return clip(f"{inp.get('subagent_type') or 'agent'}: {inp.get('description') or ''}")
    for k in ("file_path", "notebook_path"):
        if inp.get(k):
            return clip(Path(str(inp[k])).name)
    if inp.get("command"):
        return clip(str(inp["command"]).splitlines()[0] if str(inp["command"]).strip() else "", 90)
    if inp.get("pattern"):
        where = Path(str(inp["path"])).name if inp.get("path") else ""
        return clip(f"{inp['pattern']}" + (f"  in {where}" if where else ""))
    if inp.get("query"):
        return clip(inp["query"])
    if inp.get("url"):
        u = urlparse(str(inp["url"]))
        return clip((u.netloc + u.path) or inp["url"])
    if isinstance(inp.get("todos"), list):
        return f"{len(inp['todos'])} items"
    if name.startswith("mcp__"):
        parts = name.split("__")
        return clip(parts[1] if len(parts) > 1 else name)
    for v in inp.values():
        if isinstance(v, str) and v.strip():
            return clip(v)
    return ""


def tool_res(ev):
    r = ev.get("tool_response")
    if ev.get("hook_event_name") == "PostToolUseFailure" or (isinstance(r, dict) and (r.get("is_error") or r.get("error"))):
        return "failed"
    if isinstance(r, dict):
        if r.get("filePath") or r.get("file_path"):
            return "saved"
        if "stdout" in r:
            lines = [l for l in str(r.get("stdout") or "").splitlines() if l.strip()]
            return clip(lines[-1], 60) if lines else "ran"
    return "done"


def slim(ev):
    name = ev.get("hook_event_name", "")
    out = {"e": name, "sid": str(ev.get("session_id", ""))[:40], "ts": time.time()}
    for k in ("agent_id", "agent_type", "tool_use_id", "notification_type"):
        if ev.get(k):
            out[k] = clip(ev[k], 60)
    tn = ev.get("tool_name")
    if tn:
        out["tool"] = clip(tn, 60)
        out["arg"] = tool_arg(tn, ev.get("tool_input"))
        inp = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
        if tn in ("Agent", "Task"):
            out["sub"] = clip(inp.get("subagent_type") or "", 40)
            out["desc"] = clip(inp.get("description") or "", 80)
        if tn == "TodoWrite" and isinstance(inp.get("todos"), list):
            out["todos"] = [clip(t.get("content", ""), 40) for t in inp["todos"][:6] if isinstance(t, dict)]
    if name in ("PostToolUse", "PostToolUseFailure"):
        out["res"] = tool_res(ev)
    if ev.get("message"):
        out["msg"] = clip(ev["message"], 160)
    if ev.get("prompt"):
        out["prompt"] = clip(ev["prompt"], 160)
    if ev.get("last_assistant_message"):
        out["last"] = clip(ev["last_assistant_message"], 140)
    return out


# --- broadcast ---------------------------------------------------------------
clients, lock, turn = set(), threading.Lock(), []


def publish(ev):
    with lock:
        if ev["e"] == "UserPromptSubmit":
            turn.clear()
        turn.append(ev)
        del turn[:-REPLAY]
        for q in list(clients):
            try:
                q.put_nowait(ev)
            except queue.Full:
                pass


class Handler(BaseHTTPRequestHandler):
    server_version = "AgentHQRelay/1"
    site = DEFAULT_SITE
    port = 8787

    def log_message(self, fmt, *args):  # quiet: only log events
        pass

    # Only accept requests addressed to localhost (blocks DNS-rebinding tricks).
    def host_ok(self):
        host = (self.headers.get("Host") or "").split(":")[0].strip("[]")
        return host in ("localhost", "127.0.0.1", "::1")

    def own_origins(self):
        return {f"http://localhost:{self.port}", f"http://127.0.0.1:{self.port}"}

    def cors(self):
        o = self.headers.get("Origin")
        if o and (o in ALLOWED_ORIGINS or o in self.own_origins()):
            self.send_header("Access-Control-Allow-Origin", o)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Private-Network", "true")

    def deny(self, code=403):
        self.send_response(code)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_OPTIONS(self):
        if not self.host_ok():
            return self.deny()
        self.send_response(204)
        self.cors()
        self.send_header("Access-Control-Allow-Methods", "GET")
        self.send_header("Access-Control-Allow-Headers", "Last-Event-ID, Cache-Control")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self):
        # Hooks post from the command line, which sends no Origin. A browser
        # always sends one on a cross-site POST, so refuse those.
        if not self.host_ok() or self.headers.get("Origin") or self.path != "/event":
            return self.deny()
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0 or n > MAX_BODY:
            return self.deny(413)
        try:
            ev = json.loads(self.rfile.read(n))
            assert isinstance(ev, dict) and ev.get("hook_event_name")
        except Exception:
            return self.deny(400)
        s = slim(ev)
        publish(s)
        who = s.get("agent_type") or "lead"
        print(f"{time.strftime('%H:%M:%S')}  {s['e']:<18} {who:<12} {s.get('tool', '')} {s.get('arg', '')}"[:150], flush=True)
        self.send_response(204)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        if not self.host_ok():
            return self.deny()
        path = urlparse(self.path).path
        if path == "/events":
            return self.stream()
        if path == "/health":
            body = json.dumps({"ok": True, "clients": len(clients)}).encode()
            self.send_response(200)
            self.cors()
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        return self.static(path)

    def stream(self):
        o = self.headers.get("Origin")
        if o and o not in ALLOWED_ORIGINS and o not in self.own_origins():
            return self.deny()
        q = queue.Queue(maxsize=500)
        with lock:
            backlog = list(turn)
            clients.add(q)
        self.send_response(200)
        self.cors()
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "keep-alive")
        self.end_headers()
        try:
            self.wfile.write(b"retry: 2000\n\n")
            for ev in backlog:
                self.wfile.write(b"data: " + json.dumps(dict(ev, replay=True)).encode() + b"\n\n")
            self.wfile.flush()
            while True:
                try:
                    ev = q.get(timeout=15)
                    self.wfile.write(b"data: " + json.dumps(ev).encode() + b"\n\n")
                except queue.Empty:
                    self.wfile.write(b": ping\n\n")
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
        finally:
            with lock:
                clients.discard(q)

    def static(self, path):
        rel = path.lstrip("/") or "index.html"
        target = (self.site / rel).resolve()
        if target.is_dir():
            target = target / "index.html"
        if self.site.resolve() not in target.parents and target != self.site.resolve() or not target.is_file():
            return self.deny(404)
        body = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", TYPES.get(target.suffix, "application/octet-stream"))
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=int(os.environ.get("AGENT_HQ_PORT", 8787)))
    ap.add_argument("--site", default=str(DEFAULT_SITE))
    a = ap.parse_args()
    Handler.site = Path(a.site).resolve()
    Handler.port = a.port
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    srv.daemon_threads = True
    print(f"Agent Racing HQ live relay on http://localhost:{a.port}  (Ctrl+C to stop)")
    print(f"Serving the page from {Handler.site}")
    print("Waiting for Claude Code hook events…", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
