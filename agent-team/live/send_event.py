#!/usr/bin/env python3
"""Claude Code hook: forward this hook event to the Agent Racing HQ relay.

Reads the hook's JSON from stdin and POSTs it to the relay on this computer.
If the relay isn't running, it gives up within a second and does nothing.
It always exits 0 and prints nothing, so it can never block or change what
Claude Code does.

Env:
    AGENT_HQ_URL   relay address (default http://127.0.0.1:8787)
    AGENT_HQ_OFF=1 turn forwarding off without editing settings.json
"""
import os
import sys
import urllib.request


def main():
    if os.environ.get("AGENT_HQ_OFF") == "1":
        return
    data = sys.stdin.buffer.read(2_000_000)
    if not data.strip():
        return
    url = os.environ.get("AGENT_HQ_URL", "http://127.0.0.1:8787").rstrip("/") + "/event"
    req = urllib.request.Request(url, data=data, method="POST", headers={"Content-Type": "application/json"})
    # Never route a localhost call through a proxy.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    opener.open(req, timeout=0.8).close()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
