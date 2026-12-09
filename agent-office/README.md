# AIZ Intelligence (Agent Racing HQ)

Four AI agents (Lead, Researcher, Builder, Checker) working one task in a 3D F1 team garage. It runs a scripted demo by default and installs as an app from the browser.

**Live mode:** press ● Live, or open the page from the relay at http://localhost:8787, and real Claude Code hook events drive the team. Setup: `agent-team/live/README.md` on the `claude/ai-agent-animated-character-a90qkq` branch.

- `index.html`: the app (three.js r147, bundled in `vendor/`, MIT licence)
- `manifest.webmanifest`, `icons/`: app name and home-screen icon
- `sw.js`: offline cache. Change `VERSION` whenever you edit a file so installed copies update.

Served by GitHub Pages at `/agent-office/`. Open it on the phone, then use Add to Home Screen (iPhone: Safari Share menu; Android: Chrome menu, Install app).

**Team chat ↗** opens your private AIZ Intelligence chat on claude.ai. The first tap asks for the chat link and saves it on that device only (nothing is stored on this website). To change it later, hold Alt (Option) while clicking, or clear the site data.
