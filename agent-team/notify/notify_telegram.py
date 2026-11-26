#!/usr/bin/env python3
"""Send agent-team updates to your Telegram.

Claude Code runs this as a hook (see .claude/settings.json) when:
  - the Lead needs you (Notification)
  - a teammate finishes (SubagentStop)
  - the Lead finishes its turn (Stop)

Setup, once:
  1. In Telegram, message @BotFather, send /newbot, copy the token.
  2. Send any message to your new bot.
  3. Create ~/.claude/agent-notify.env containing:
        TELEGRAM_BOT_TOKEN=123456:ABC...
  4. Run:  python3 agent-team/notify/notify_telegram.py --setup
     It prints your chat id. Add it to the same file:
        TELEGRAM_CHAT_ID=987654321
  5. Run:  python3 agent-team/notify/notify_telegram.py --test

Options (in the env file or the environment):
  AGENT_NOTIFY_INCLUDE_TEXT=0   send event names only, never message text
  AGENT_NOTIFY_DRY_RUN=1        print instead of sending (for testing)

The token never goes in this repository. If the official Telegram channel
plugin is set up, its token file (~/.claude/channels/telegram/.env) is reused.
The script always exits 0 so it can never block or break the agents.
"""
import json
import os
import sys
import urllib.parse
import urllib.request

HOME = os.path.expanduser("~")
CONFIG_FILES = [
    os.path.join(HOME, ".claude", "agent-notify.env"),
    os.path.join(HOME, ".claude", "channels", "telegram", ".env"),
]
MAX_TEXT = 280


def load_config():
    cfg = {}
    for path in CONFIG_FILES:
        try:
            with open(path, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, value = line.split("=", 1)
                    cfg.setdefault(key.strip(), value.strip().strip('"').strip("'"))
        except OSError:
            pass
    for key in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID",
                "AGENT_NOTIFY_INCLUDE_TEXT", "AGENT_NOTIFY_DRY_RUN"):
        if os.environ.get(key):
            cfg[key] = os.environ[key]
    return cfg


def call(token, method, params=None, timeout=8):
    url = f"https://api.telegram.org/bot{token}/{method}"
    data = urllib.parse.urlencode(params or {}).encode() if params else None
    with urllib.request.urlopen(url, data=data, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def short(text):
    text = " ".join(str(text).split())
    return text if len(text) <= MAX_TEXT else text[: MAX_TEXT - 1] + "…"


def build_message(event, include_text):
    name = event.get("hook_event_name", "")
    project = os.path.basename(event.get("cwd") or os.getcwd())
    if name == "Notification":
        head = f"🔔 Your agents need you ({project})"
        body = event.get("message", "")
    elif name == "SubagentStop":
        who = event.get("agent_type") or event.get("subagent_type") or "A teammate"
        head = f"✅ {str(who).capitalize()} finished ({project})"
        body = event.get("last_assistant_message", "")
    elif name == "Stop":
        head = f"🏁 Lead is done or waiting for you ({project})"
        body = event.get("last_assistant_message", "")
    else:
        head = f"ℹ️ {name or 'Agent update'} ({project})"
        body = ""
    if include_text and body:
        return f"{head}\n{short(body)}"
    return head


def send(cfg, text):
    if cfg.get("AGENT_NOTIFY_DRY_RUN") == "1":
        print(f"[dry run] would send: {text}")
        return
    token, chat = cfg.get("TELEGRAM_BOT_TOKEN"), cfg.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        return
    call(token, "sendMessage", {"chat_id": chat, "text": text,
                                "disable_web_page_preview": "true"})


def setup(cfg):
    token = cfg.get("TELEGRAM_BOT_TOKEN")
    if not token:
        print("No TELEGRAM_BOT_TOKEN found. Put it in ~/.claude/agent-notify.env first.")
        return 1
    updates = call(token, "getUpdates").get("result", [])
    chats = {}
    for u in updates:
        msg = u.get("message") or u.get("edited_message") or {}
        chat = msg.get("chat") or {}
        if chat.get("id"):
            chats[chat["id"]] = chat.get("username") or chat.get("first_name") or ""
    if not chats:
        print("No messages yet. Send any message to your bot in Telegram, then run --setup again.")
        return 1
    for cid, who in chats.items():
        print(f"TELEGRAM_CHAT_ID={cid}    ({who})")
    print("Add the line for YOUR account to ~/.claude/agent-notify.env")
    return 0


def main():
    cfg = load_config()
    args = sys.argv[1:]
    try:
        if "--setup" in args:
            return setup(cfg)
        if "--test" in args:
            send(cfg, "👋 Test from your agent team. Notifications are working.")
            print("Sent (check Telegram).")
            return 0
        raw = sys.stdin.read() if not sys.stdin.isatty() else ""
        event = json.loads(raw) if raw.strip() else {}
        include_text = cfg.get("AGENT_NOTIFY_INCLUDE_TEXT", "1") != "0"
        send(cfg, build_message(event, include_text))
    except Exception as exc:  # never break the agents because of a notification
        if "--setup" in args or "--test" in args:
            print(f"Failed: {exc}")
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
