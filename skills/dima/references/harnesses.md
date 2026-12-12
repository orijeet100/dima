# Plugging Dima into different AIs

Dima is just markdown + an `AGENTS.md`, so there are three ways in.

## A. Agents that read files and skills
Install this skill once per harness, and point it at Dima with `DIMA_DIR` (or keep Dima at `~/dima`).

| Harness | Skill folder (global) | Notes |
|---|---|---|
| Claude Code | `~/.claude/skills/` | Also reads `CLAUDE.md` when started inside Dima |
| OpenAI Codex CLI | `~/.codex/skills/` (also `~/.agents/skills/`) | Reads `AGENTS.md` natively |
| Gemini CLI | `~/.gemini/skills/` | Reads `GEMINI.md` when started inside Dima |
| GitHub Copilot | `~/.copilot/skills/` | Project-level: `.github/skills/` |
| Cursor, Windsurf, OpenCode, Kiro, Amp, Goose, Cline… | via the `skills` CLI | |

Fastest: `npx skills add orijeet100/dima` (the open-source skills CLI installs into many agents at once), or from a clone: `python3 skills/dima/scripts/dima.py install --harness all` (symlinks into the paths above; `--dry-run` to preview).

Paths change between releases; if one doesn't work, check that harness's docs for its skills folder.

Without the skill: open any agent with Dima as its working directory. `AGENTS.md` (or `CLAUDE.md` / `GEMINI.md`) tells it the rules.

## B. Chat apps (claude.ai, ChatGPT, Gemini)
```bash
python3 scripts/dima.py pack --tier personal --budget 12000
```
- **claude.ai Project / ChatGPT Project / custom GPT / Gemini Gem** → upload `dist/context-personal.md` as knowledge.
- **ChatGPT custom instructions / "about me" fields** → paste `dist/custom-instructions-personal.txt`.
- At the end of a chat session, ask for a "Dima updates" block and paste it into `inbox.md`.
Re-run `pack` after each refine.

## C. MCP clients
Any MCP client can read Dima through a filesystem or markdown-memory MCP server pointed at the folder (read-only is safest for clients you trust less). The `AGENTS.md` rules still apply.

## Local models (Ollama, LM Studio, Hermes Agent, OpenClaw…)
Either run the agent harness inside the Dima folder, or put `dist/context-personal.md` in the system prompt. Smaller models do better with a tighter budget: `--budget 3000` packs `core.md`, `now.md` and the highest-priority files first.

## Syncing across machines
Clone the private repo to `~/dima` on each machine; `git pull` before sessions, commit after. Agents should commit but only push when asked.
