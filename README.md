# Dima

*Dimag (दिमाग) is Hindi for "brain".*

**Dima remembers you, not your apps.** It's one memory layer about who you are and what you've lived through, shared by every AI you use. A folder of plain markdown files — who you are, what you've experienced, your work, education, preferences, the people in your life, your story — kept in a private git repo. Claude, ChatGPT, Gemini, Codex, Cursor, Copilot and local models can all read it; the agents that can write keep it up to date, and it gets better each time you run a refine.

Free, MIT-licensed, no server, no database, no vendor lock-in.

**What goes in:** your identity, experiences, work and education, skills, goals, preferences, the people in your life, your journey.
**What stays out:** your apps' data. No emails, tickets, calendar entries, documents, transactions, account lists or logins. Dima keeps the distilled fact ("led the v2 launch"), never the records behind it. The test: *would it still be true about you if you switched every app tomorrow?*

How it compares to app-memory tools like Mem0: those give apps memory of their users. Dima gives **you** one memory that every AI you use can read, in plain files you control.

```
~/dima
├── AGENTS.md          rules any AI follows (CLAUDE.md / GEMINI.md point here)
├── core.md            always-load summary, < 700 words
├── now.md             what's true this month
├── index.md           generated map, one line per file
├── identity/  work/  education/  preferences/  people/  life/
├── inbox.md           facts AI noticed, waiting for your review
├── changelog.md
└── _meta/             LEARNINGS.md (how the system should evolve) · questions.md (gaps)
```

## Why this design

- **Markdown + git**: you can read, edit, diff and roll back everything. Nothing is hidden in a vendor's memory.
- **Agent Skills standard**: `SKILL.md` is an open format that Claude Code, Codex, Gemini CLI, Copilot, Cursor and dozens of other agents read. One skill, everywhere.
- **`AGENTS.md` travels with the data**: even an agent without the skill knows the rules when it opens the folder.
- **Progressive loading**: agents read `core.md`, then `index.md`, then only the files they need. No dumping your whole life into every prompt.
- **Privacy tiers**: every file is `public`, `personal` or `private`, and `<!-- private -->` blocks hide passages. Exports respect tiers, so a résumé-safe pack never contains your non-compete or your family.
- **Guardrails**: a pre-commit hook and CI lint block passwords, API keys, card numbers and ID numbers.

## Self-refining, in two loops

1. **Data loop.** During any session an agent writes what you explicitly asked it to save, and drops everything else it noticed into `inbox.md`. `refine` merges the inbox, asks about contradictions, resolves `(?)` facts, refreshes stale files, trims `core.md`, re-indexes and logs the changes.
2. **System loop.** During refine the agent also writes down friction in `_meta/LEARNINGS.md` ("needed writing samples, no file had them") and proposes structural changes. You approve them, they get applied, and anything that would help everyone goes under "Worth sending upstream" for an issue or PR here.
3. **Session loop.** During a session you've opted into, the agent writes a short timestamped log: questions it asked, waits, corrections, errors. A separate observer agent (`skills/dima/agents/dima-observer.md`) reviews the log cold, ranks the friction by how much of your time it cost, and proposes patches. Lessons with your details removed can go back upstream, so the next person's setup is shorter.

## Quick start

```bash
# 1. install the skill into your agents
npx skills add orijeet100/dima
#    or: git clone … && python3 skills/dima/scripts/dima.py install --harness all

# 2. create your Dima
python3 skills/dima/scripts/dima.py init ~/dima
cd ~/dima && git init && git config core.hooksPath .githooks
gh repo create my-dima --private --source=. --push      # keep it PRIVATE

# 3. fill it — the agent does the research
#    open any agent and say:
#    "set up my Dima from linkedin.com/in/<you>, github.com/<you> and <your site> — résumé attached"
```

**What setup takes from you:** about 10 minutes. You paste links (plus a LinkedIn export or PDF, since LinkedIn blocks bots), review one numbered list of drafts ("drop 3, fix 5"), and answer about 6 questions research can't answer: how you want AI to talk to you, what's happening now, key people, goals. The agent imports GitHub and LinkedIn, reads your site and résumé, searches for publications and talks, cites every source and flags conflicts instead of guessing. Nothing enters Dima until you accept it.

## Adding and removing things

Just say it to any agent: *"remember I moved to Austin"*, *"forget everything about my old startup"*, *"make that private"*, *"undo that"*. The agent finds every file the fact appears in, shows you what it will change, and logs it. From a terminal:

```bash
dima.py add "Moved to Austin (2027-02)" --to now.md --section Life
dima.py find "old startup"
dima.py forget "old startup"          # lists every line everywhere, asks which to remove
```
Forgetting removes the text from every file, including the inbox, drafts and changelog, and logs only *that* something was removed. `references/editing.md` covers purging git history too.

Then, from any agent: *"check my Dima"*, *"remember that I moved to Austin"*, *"refine my Dima"*.

For chat apps that can't read files:

```bash
python3 scripts/dima.py pack --tier personal   # → dist/context-personal.md for Projects / GPTs / Gems
python3 scripts/dima.py pack --tier public     # résumé-safe
```

## Commands

| | |
|---|---|
| `dima.py status` | files by tier, inbox count, stale files |
| `dima.py lint` | frontmatter, broken links, secret scan, staleness, unconfirmed facts |
| `dima.py index` | regenerate `index.md` |
| `dima.py new PATH "Title"` | new file with valid frontmatter |
| `dima.py add` / `find` / `forget` | one-step add, search everywhere, remove everywhere |
| `dima.py import-github USER` / `import-linkedin ZIP` | research drafts from GitHub / LinkedIn export |
| `dima.py drafts` / `accept` / `reject` | review research before it enters Dima |
| `dima.py pack --tier T --budget N` | single-file export |
| `dima.py init PATH` / `install` | scaffold a Dima / link the skill into agents |

Python 3.9+, standard library only.

## Layout of this repo

```
skills/dima/
  SKILL.md                 the skill
  scripts/dima.py         maintenance CLI
  references/              schema · bootstrap (research) · editing · refine · interview · harnesses
  templates/               the starter Dima `init` copies
```

## Contributing

Real-world `LEARNINGS.md` entries are the best input: open an issue describing the friction and the change that fixed it. Please never paste your own Dima's personal content into an issue.

## License

MIT
