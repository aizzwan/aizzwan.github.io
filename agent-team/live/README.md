# Live connection: watch the real team in Agent Racing HQ

Your Claude Code agent team drives the 3D garage. When the Lead calls a tool, the Lead walks to that station. When it hands work to the Researcher, the Researcher gets up. A permission prompt sends that agent to race control. When the turn ends, the crew runs a pit stop.

## How it works

```
Claude Code ──hooks──▶ send_event.py ──POST──▶ relay.py (localhost:8787) ──SSE──▶ Agent Racing HQ page
```

1. Hooks in `.claude/settings.json` run `send_event.py` on these events: UserPromptSubmit, PreToolUse, PostToolUse, PostToolUseFailure, Notification, SubagentStart, SubagentStop and Stop. They run with `async: true`, so they never slow Claude down or change what it does.
2. `send_event.py` posts the event to the relay. If the relay isn't running, it gives up within a second and does nothing.
3. `relay.py` trims each event to a few short fields and streams them to the page. It drops file contents, edits and tool output, cuts each field to about 120 characters, and masks anything that looks like a token or password.

## Run it

You need Python 3 on the **same computer where Claude Code runs**. It uses the standard library only, so there is nothing to install.

```bash
cd aizzwan.github.io          # this repo
python3 agent-team/live/relay.py
```

Open **http://localhost:8787** in a browser on that computer. The page connects by itself, and the top line turns green: "Live · connected". Then start Claude Code in this folder and give the Lead a task.

On the installed app or the GitHub Pages site, press **● Live** instead. Chrome and Edge allow this; your browser may ask to allow access to devices on your local network. Safari blocks a secure page from reading a plain-HTTP localhost feed, so on a Mac with Safari use http://localhost:8787.

## What maps to what

| Hook event | In the garage |
|---|---|
| UserPromptSubmit | The prompt becomes "Your task"; lap timing resets |
| PreToolUse / PostToolUse | The agent walks to the station and works until the tool returns |
| `TodoWrite`, `Skill` | Strategy board |
| `Read`, `Grep`, `Glob` | Data files |
| `WebSearch`, `WebFetch`, any `mcp__` tool | Live timing |
| `Bash` | Telemetry |
| `Write`, `Edit`, other tools | Own desk |
| `Agent` / `Task` | Lead briefs the teammate, then laps the car until the teammate returns |
| SubagentStart / SubagentStop | Teammate starts / reports back. Tool calls inside a subagent carry `agent_id` and `agent_type`, so they are drawn on that teammate |
| Notification (permission prompt) | Agent goes to race control; the card says to answer in Claude Code |
| Stop | Turn finished; a pit stop runs if the turn used 3 or more tools |

Teammates are matched by name: `researcher` and `Explore` go to the Researcher, `builder` to the Builder, `checker` or any reviewer or tester to the Checker. An agent type that matches none of these goes to whichever teammate is least busy.

## Limits, said plainly

- **Same computer only.** The relay listens on 127.0.0.1. Cloud sessions (claude.ai/code, the phone app) run their hooks in a cloud container, which cannot reach your laptop. Live mode is for Claude Code running in your terminal or desktop app.
- **One session at a time.** The page follows the session that sent the latest prompt.
- **Thought bubbles are not the model's thinking.** Hooks report actions (tool calls, prompts, stops), not reasoning. The page shows the action and a plain label for it.
- **Times are real** wall-clock seconds between hook events. They include time spent waiting for your approval.
- **Privacy.** Commands and file names appear on the page. Only this computer can see them. Other websites cannot read the feed: only http://localhost:8787 and https://aizzwan.github.io may connect, requests must be addressed to localhost, and browser POSTs are refused.

## Turn it off

- Stop the relay with Ctrl+C. The hooks keep running but do nothing.
- Or set `AGENT_HQ_OFF=1` in your environment.
- Or delete the `send_event.py` entries from `.claude/settings.json`.

Options: `relay.py --port 9000` (then set `AGENT_HQ_URL=http://127.0.0.1:9000` for the hooks), `relay.py --site path/to/page`.
