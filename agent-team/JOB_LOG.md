# Job description log

Every time you improve a teammate's job description, add a line here.
After 5–10 tasks you will see which rules matter, and which agent needs the most coaching.

| Date | Agent | What went wrong or right | Rule added or changed |
|---|---|---|---|
| 2026-11-26 | all | First version written | Version 1 of LEAD.md, researcher.md, builder.md, checker.md |
| 2026-11-26 | researcher | Youth unemployment figures ranged from 7% to 16% across sources | Always label the age range and survey month |
| 2026-11-26 | checker | — | Statistics without an age range are a FAIL |
| 2026-11-26 | lead | Added Telegram as a way to talk to the team | LEAD.md v2: Telegram reply rules, approval scope, no sensitive data in chat |

## How to add a lesson (paste into Claude Code after a task)

```
Review how the team did on agent-team/work/<task>/.
Here is my feedback: <what was good, what was wrong>.
Propose one or two rule changes to the relevant job descriptions
(agent-team/LEAD.md or .claude/agents/*.md). Show me the change before saving it,
then bump the version number and add a row to agent-team/JOB_LOG.md.
```
