# Agent team

A Lead and three specialists that run one task at a time, with you approving anything
that leaves the workspace. Each agent's job description is a plain file you improve over time.

| Who | Job description | Can use | Cannot |
|---|---|---|---|
| Lead (the main Claude session) | `agent-team/LEAD.md` | Everything, through its teammates | Act outside without asking you |
| Researcher | `.claude/agents/researcher.md` | Web search, web pages, read files, write notes | Write the deliverable |
| Builder | `.claude/agents/builder.md` | Read, write and edit files | Use the web (works only from notes) |
| Checker | `.claude/agents/checker.md` | Read files, open sources, run calculations | Edit anything |

The tool limits are deliberate. The builder can't add unsourced facts because it has no web
access, and the checker stays independent because it can't edit.

## Where you prompt: three places only

1. **Start a task.** Fill in a brief, then paste the start prompt.
2. **Answer the Lead.** It asks you to clarify at the start, and asks for approval before
   anything leaves the workspace.
3. **Give feedback.** After the task, tell the team what to keep or change. The job
   descriptions get updated and logged.

## Step by step

1. Open Claude Code on this repository: the desktop app, the terminal (`claude`), or a
   cloud session at claude.ai/code. The subagents in `.claude/agents/` load automatically.
2. Copy `TASK_BRIEF_TEMPLATE.md` to `work/<task-name>/brief.md` and fill it in.
   See `examples/example-brief.md` for a worked example.
3. Paste the start prompt from the bottom of the template. **(Prompt 1)**
4. Answer the Lead's clarifying questions, or tell it to assume. **(Prompt 2)**
5. Watch it plan and delegate. You can type `/agents` in Claude Code to see the team.
6. Approve or deny when it stops at the approval gate. **(Prompt 2 again)**
7. Read `work/<task-name>/report.md` and the deliverable.
8. Give feedback with the prompt in `JOB_LOG.md`. **(Prompt 3)**

> **Privacy:** `agent-team/work/` is excluded from git because this repository is public.
> Task briefs and outputs stay on the machine running Claude Code. For real work with
> names, travel plans or internal documents, copy this kit into a **private** repository.

## Improving the team over time

- Change one or two rules at a time, so you can tell what helped.
- Put rules in the agent that breaks them: a wrong number is the researcher's or the
  checker's job, not the Lead's.
- Every 5 tasks, ask the Lead: "Read JOB_LOG.md. Which rules are we repeating? Simplify
  the job descriptions."
- If an agent's description passes about 80 lines, it is doing too much. Split the role.

## Watch the cost

Several agents use several times more usage than a single chat. For a quick question,
just ask Claude directly. Use the team when the task has research, a deliverable, and
something worth checking.
