# My Dima

A private, model-agnostic memory layer about me: plain markdown, versioned in git, readable by any AI.

## Layout

```
_drafts/           research waiting for your review (not indexed or exported)
core.md            always-load summary (keep < 700 words)
now.md             what's true this month
index.md           auto-generated map — run `python3 scripts/dima.py index`
identity/          who I am, values, goals, public profiles
work/              career summary, experience/, projects/, skills
education/         schools and degrees
preferences/       how AI should talk to me, tools I use, work style
people/            one file per person
life/              timeline of my journey, private notes
inbox.md           facts AI noticed, waiting for my review
changelog.md       what changed and when
_meta/             LEARNINGS.md (how the system should evolve), questions.md (gaps)
AGENTS.md          the rules every AI follows here (CLAUDE.md / GEMINI.md point to it)
```

## Plug it into any AI

| Where | How |
|---|---|
| Claude Code, Codex, Gemini CLI, Copilot, Cursor, OpenCode… | Install the `dima` skill and set `DIMA_DIR` to this folder, or just open an agent *in* this folder — it reads `AGENTS.md`. |
| claude.ai Projects, ChatGPT Projects / custom GPTs, Gemini Gems | `python3 scripts/dima.py pack --tier personal` → upload `dist/context-personal.md` as knowledge. |
| ChatGPT custom instructions / any "about me" box | Paste `dist/custom-instructions-personal.txt`. |
| Any MCP client | Point a filesystem- or markdown-memory MCP server at this folder. |
| Local models (Ollama, LM Studio, Hermes…) | Put `dist/context-personal.md` in the system prompt, or run an agent harness in this folder. |

## Everyday commands

```bash
python3 scripts/dima.py status            # health check
python3 scripts/dima.py lint              # frontmatter, links, secret scan, stale files
python3 scripts/dima.py index             # rebuild index.md
python3 scripts/dima.py new people/sam.md "Sam Lee" --type person --visibility private
python3 scripts/dima.py add "Moved to Austin" --to now.md --section Life   # add one fact
python3 scripts/dima.py find "acme"                # everywhere it's mentioned
python3 scripts/dima.py forget "acme"              # remove it everywhere (asks first)
python3 scripts/dima.py drafts                     # review research drafts → accept / reject
python3 scripts/dima.py pack --tier public --budget 4000   # résumé-safe pack
```

Ask any agent: **"refine my Dima"** to merge the inbox, fix staleness, trim core.md and log what changed.

## Safety
- Keep this repo **private**.
- `git config core.hooksPath .githooks` enables a pre-commit secret scan.
- Never store passwords, keys, 2FA codes, or card/bank/ID numbers. Write where they live instead.
