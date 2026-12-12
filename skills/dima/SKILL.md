---
name: dima
description: Build and maintain Dima, the user's personal brain — a private, git-backed folder of markdown files about who they are and what they've lived through (identity, experiences, work, education, preferences, people, life story), shared by every AI they use. Use when they want to build or set up a personal brain, memory or "AI that knows me"; say "check/use my Dima" or "my brain", "remember/forget this", "refine my Dima"; give their LinkedIn/GitHub to set one up; or when personal context would improve the answer (bios, cover letters, interview prep).
license: MIT
---

# Dima

Dima is a folder of plain markdown files that describes one person, kept in a private git repo and shared by every AI they use. This skill teaches any agent to **find it, read only what's needed, write back carefully, and refine it over time** — including refining its own conventions.

Dima carries its own rules in `AGENTS.md`. **If Dima's `AGENTS.md` differs from this file, Dima wins** — the owner may have customised it.

## What belongs in Dima

Dima is memory of **the person** — identity, experiences, work history, education, skills, goals, preferences, the people in their life, their journey. It is **not** a copy of their apps: no email or chat contents, tickets, calendar entries, documents, transactions, account inventories, settings or logins. Test before writing anything: *would this still be true about them if they switched every app tomorrow?* If a task needs app data, use that app's connector at the time and leave Dima out of it. Distil, don't mirror: "led the v2 launch" goes in; the 40 tickets behind it don't.

## 1. Find Dima

Check in order, stop at the first folder containing both `core.md` and `AGENTS.md`:
1. `$DIMA_DIR`
2. the current directory or any parent
3. `~/dima`, then `~/.dima`

If none exists and the user wants one, go to **Setup** (§6). If you can't access files at all (a chat app), ask the user to upload `dist/context-personal.md` — or work from whatever they paste.

## 2. Read — progressively, never all at once

1. `core.md` — always. It's capped at ~700 words and covers most tasks.
2. `now.md` — when anything time-sensitive matters (current job, city, plans).
3. `index.md` — one line per file. Pick only the files whose summary matches the task.
4. Open those files. Stop when you have enough.

Use what you read where it changes the answer. Don't recite Dima back to the user, and don't drag unrelated personal details into answers. Files marked `visibility: private` and `<!-- private -->` blocks are for the owner's eyes: use them to inform your work, but don't put them into anything that will be shared (a cover letter, a public post, a pack for a third party) unless the user asks.

If what the user says now conflicts with Dima, believe the user and offer to update the file.

## 3. Write — small, true, reviewable

**Durable and about the person only** (see *What belongs in Dima*). Save things that will still matter in a month: role changes, moves, people and how they relate, decisions, stated preferences about how you should work, corrections. Skip moods, errands, and your own suggestions (unless the user adopts one — then save their decision, not your reasoning).

**Two paths:**
| Situation | Do |
|---|---|
| User explicitly asks ("remember…", "update my Dima…") or corrects a stored fact | Edit the right file directly, bump `updated:`, add a line to `changelog.md` |
| You noticed something durable but weren't asked, or you inferred it | Append `- [ ] YYYY-MM-DD · <tool> · <target file> · <fact> · source: said/inferred` to `inbox.md` |

**Rules**
- One subject per file. Facts about a person go in `people/<name>.md`, about a job in `work/experience/<company>.md`.
- One fact per bullet; date it when time matters. Mark anything not confirmed with `(?)`. Never inflate one mention into a trait.
- Every knowledge file has frontmatter: `title, type, visibility, updated, review, tags, summary` (see `references/schema.md`). The `summary` is what agents see in `index.md` — make it specific.
- New file: `python3 scripts/dima.py new <path> "<Title>" --type <type> --visibility <tier>`; afterwards `python3 scripts/dima.py index`.
- Link related files with `[[file-stem]]`.
- Keep `core.md` short. If adding to it pushes it past ~700 words, move detail into a topic file.
- **Never store** passwords, API keys, tokens, 2FA/recovery codes, full card/bank account numbers, or government ID numbers — only *where* they live. `dima.py lint` fails on these.
- If the folder is a git repo and the user is fine with it, commit with `dima: <what changed>`. Never push without being asked.

When you can't write files (chat apps), end the session by giving the user a short **"Dima updates"** block — file path + bullet to add — that they can paste or hand to an agent that can write.

### Adding, changing, forgetting — make each one a single step for the user

The user should never have to know which file something lives in. Translate plain requests into edits:

| User says | You do |
|---|---|
| "remember I switched to Neovim" | Pick the file (`preferences/tools-and-stack.md`), add the bullet — or `dima.py add "…" --to FILE --section H`. Reply with one line saying where it went. |
| "actually I left Acme in March" | `dima.py find acme`, fix **every** place it appears (core, now, timeline, experience file), bump `updated:`. |
| "forget my ex" / "remove the bit about X" | `dima.py forget "X" --dry-run` → show the user the numbered list → remove what they confirm (`--pick 1,3` or `--yes`). Also rewrite any `summary:`/`title:` lines flagged `[header]`. The changelog records *that* something was removed, never *what*. If it was pushed and is sensitive, offer the history purge in `references/editing.md`. |
| "make that private" | Move the file to `visibility: private`, or wrap the passage in `<!-- private -->` … `<!-- /private -->`. |
| "undo that" | `git log -p -3` to find it, then `git revert` (or restore the lines by hand if it isn't committed). |
| "what do you know about X?" | `dima.py find X` and summarise — the user can then keep, fix or forget. |

Details and edge cases: `references/editing.md`.

## 4. Refine — the self-improving loop

Run when the user says "refine my Dima", when `inbox.md` has 10+ unchecked items, or when `dima.py status` shows stale files. Full procedure: `references/refine.md`. Summary:

1. **Inbox** → merge confirmed items, ask about ambiguous or contradictory ones, drop rejected ones.
2. **Now** → move finished items out of `now.md` into topic files or `life/timeline.md`.
3. **Lint** → `python3 scripts/dima.py lint`; fix errors; for each stale file ask the user one question that would refresh it; resolve `(?)` facts by asking.
4. **Trim** `core.md` back under budget.
5. **Index** → `python3 scripts/dima.py index`.
6. **Log** → dated entry in `changelog.md`.
7. **Improve the system** → in `_meta/LEARNINGS.md`, record friction you hit (a file you needed that didn't exist, a misleading summary, a rule that got in the way) and **propose** structural changes. Apply them only after the user approves, then move them to "Applied". Ideas that would help every user go under "Worth sending upstream" so the owner can open an issue/PR on this skill's repo.
8. **Gaps** → refresh `_meta/questions.md` with the few questions whose answers would most improve Dima.

This is what makes the skill self-refining: the data improves through the inbox, and the *structure* improves through LEARNINGS — always with the owner approving changes.

## 5. Export to tools that can't read files

```bash
python3 scripts/dima.py pack --tier personal            # dist/context-personal.md  (Claude/ChatGPT Projects, Gemini Gems)
python3 scripts/dima.py pack --tier public --budget 4000 # résumé-safe pack for anything public
```
`pack` also writes `dist/custom-instructions-<tier>.txt` (≤1500 chars, from `core.md`) for "about me" boxes. Tiers: `public` ⊂ `personal` ⊂ `private`; `<!-- private -->` blocks are stripped below the private tier. More in `references/harnesses.md`.

## 6. Setup — research first, ask last

The user's job is to hand over links and review drafts, not to type their life story. Target: about 10 minutes of their time. Full playbook: `references/bootstrap.md`.

1. **Ask for links, all in one message**: LinkedIn (data-export .zip, or the profile saved as a PDF; LinkedIn pages usually can't be fetched), GitHub username, personal site, Google Scholar/ORCID, a résumé, and optionally a memory export from other assistants ("List everything you remember about me as bullet points"). Any subset is fine.
2. `python3 scripts/dima.py init ~/dima` (if no Dima exists yet).
3. **Research** — you do this work:
   - `dima.py import-github <user>` and `dima.py import-linkedin <export.zip>` produce drafts and inbox items. If the script can't reach the GitHub API, read the profile and portfolio with your web tools instead.
   - Read the résumé, the PDF and the site yourself; web-search the person's name plus their employer or school for publications, talks, press and open-source work. Count a hit only if at least two details match (employer, school, city, co-authors); otherwise drop it.
   - Write whole new files into `_drafts/` (same paths as Dima) and single facts into `inbox.md`, each with its source. Mark inferences `(?)`. Flag conflicts between sources instead of choosing one.
   - Research only the user themself, at their request. Never build a Dima about someone else.
4. **Draft `core.md`, `now.md` and `life/timeline.md`** from what you found.
5. **One review pass**: show a compact numbered list grouped by file ("Keep all? Drop #4, #9? Fix #6?"), then run `dima.py accept`/`reject` and merge the inbox.
6. **Interview only for what research can't find**, about 6 questions from `references/interview.md` (how they want AI to talk to them, what's happening now, goals, key people, tools). File the answers as you go.
7. Delete unused `example-*.md` templates, run `lint` and `index`, write the first changelog entry, and offer `git init` plus a **private** GitHub repo (`gh repo create … --private`). Push only once the user says yes.

## 7. Session learning (opt-in): how the skill gets less frictionless over time

When the user opts in ("log this session", or a setup session where they want to help improve the skill):
1. `dima.py session start --goal "<goal>"` at the start.
2. Log as you go with `dima.py log <kind> "<short gist>"`: each user message (`user`, with `--words N`), each question you ask (`ask`), each time the user has to wait or act outside the chat (`wait`), each correction (`fix`), confusion (`confused`), tool failure (`error`) and finished stage (`milestone`). Log gists, not verbatim personal details.
3. At natural checkpoints and at the end, hand the log to the **observer** (`agents/dima-observer.md`) running as a separate agent. It has not seen the session and reviews it cold. It writes a private review, proposes patches in `_meta/LEARNINGS.md`, and adds de-identified upstream notes.
4. Show the user the top findings. Apply patches only with their OK. Upstream notes can become issues or PRs on the skill repo.

Session logs are private, live in `_meta/sessions/`, aren't indexed or exported, and **are** reached by `forget`.

## Commands

| Command | Does |
|---|---|
| `dima.py status` | files by tier, inbox count, stale files, last refine |
| `dima.py lint [--secrets-only]` | frontmatter, links, secret scan, staleness, unconfirmed facts |
| `dima.py index` | regenerates `index.md` |
| `dima.py new PATH "Title"` | new file with valid frontmatter |
| `dima.py add "fact" [--to FILE --section H --private]` | add one fact (no `--to` → inbox) |
| `dima.py find TERM` | every line mentioning TERM, drafts included |
| `dima.py forget TERM [--dry-run --pick 1,3 --yes]` | remove those lines everywhere; logs *that*, not *what* |
| `dima.py import-github USER` / `import-linkedin ZIP` | research drafts from public GitHub / LinkedIn export |
| `dima.py drafts` / `accept` / `reject` | review drafts before they enter Dima |
| `dima.py session start/end/stats` · `dima.py log KIND "text"` | session log the observer learns from |
| `dima.py pack --tier T --budget N` | single-file export for chat apps |
| `dima.py init PATH` | scaffold a new Dima |
| `dima.py install --harness all` | symlink this skill into Claude Code, Codex, Gemini CLI, Copilot, `~/.agents` |

The script is Python 3.9+, standard library only. Inside a Dima use `scripts/dima.py`; otherwise use the copy in this skill folder.
