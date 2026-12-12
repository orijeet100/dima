# AGENTS.md — how to use this Dima

This repository is a **Dima**: plain markdown files describing one person — who they are, their experiences, work, education, preferences, the people in their life and their life story. It is model-agnostic. Any AI (Claude, ChatGPT, Gemini, Codex, Cursor, a local model) can read and maintain it by following the rules below. The owner edits it by hand too; their edits always win.

## 0. What Dima holds — you, not your apps

Dima remembers **the person**: who they are, what they've lived and worked through, what they know, what they want, how they like to work, and the people in their life. It is **not** a mirror of their apps.

| Belongs in Dima | Stays in the app it came from |
|---|---|
| "Led the Triage v2 launch; cut review time 35%" | The Jira tickets, PRs and Slack threads about it |
| "Prefers short answers; works best with deep-focus mornings" | Calendar events, app settings, notification configs |
| "Moved to Austin in Feb 2027" | Lease PDFs, utility accounts, addresses on file |
| "Dana is my manager; we do Tuesday 1:1s" | Email threads with Dana |
| "Uses Obsidian for notes" (one line, if it helps an AI help them) | What's inside the Obsidian vault, account lists, logins, transactions |

**The test:** *would this still be true about the person if they switched every app tomorrow?* If yes, it can go in. If it only describes an app's contents or state, leave it there. An agent that needs app data should use that app's connector at the time, not copy it into Dima.

## 1. Reading — load as little as you need

1. Read `core.md` first. It is short on purpose and is enough for most tasks.
2. If you need more, read `index.md` (one line per file) and open **only** the files whose summary matches the task.
3. Read `now.md` for anything time-sensitive (current job, city, active projects). Facts in topic files may be older.
4. Never paste the whole Dima into context. Never recite it back to the owner; use it where it changes your answer.
5. If Dima conflicts with what the owner says in the conversation, trust the owner and offer to update Dima.

| Task | Open |
|---|---|
| Write a bio, cover letter, intro email | `core.md`, `work/career-summary.md`, relevant `work/experience/*` |
| Interview prep / "tell me about a project" | `work/experience/*`, `work/projects/*` |
| Anything about how they like answers | `preferences/communication.md` |
| Public profiles, links | `identity/online-presence.md` |
| Tools they prefer | `preferences/tools-and-stack.md` |
| Someone they mention by name | `people/<name>.md` |
| "Where was I in <year>" / life story | `life/timeline.md` |

## 2. Writing — keep it true, small and reviewable

**Capture what is durable and about the person** (see §0). Write when the owner states something that will still matter in a month: a new job, a move, a preference about how you should work, a person and how they relate, a decision, a correction. Skip one-off moods, today's errands, and your own suggestions.

**Three write paths:**
- **Direct edit** — the owner explicitly told you (“remember…”, “update my Dima…”, a clear correction of a stored fact). Edit the right file (or `python3 scripts/dima.py add "<fact>" --to <file> [--section <heading>]`), bump `updated:`, add a changelog line. Tell the owner in one line where it went.
- **Inbox** — anything you *noticed* but weren't asked to save, or anything you inferred. Append to `inbox.md` as an unchecked item. The owner (or a refine pass) decides.
- **Drafts** — research results (from LinkedIn, GitHub, websites, documents) go into `_drafts/` with the same paths they'd have in Dima. They are invisible to `index`, `lint` and `pack` until the owner reviews them (`dima.py drafts`, `accept`, `reject`).

**Changing and forgetting.** A fact can appear in several files. Before changing or removing one, run `python3 scripts/dima.py find "<term>"` and handle every hit. To remove: `dima.py forget "<term>" --dry-run`, show the owner the list (it offers to delete whole files about the subject, deletes lines elsewhere, and redacts the changelog), then `--pick`/`--yes`. Never write the forgotten content into the changelog. Details: the skill's `references/editing.md`.

**Fact format.** Short bullets, one fact per line, dated when time matters: `- Started at Acme as Staff Engineer (2026-03)`. Mark anything not directly confirmed with `(?)`. Don't upgrade one mention into a trait.

**One subject, one file.** Facts about Sam go in `people/sam.md`, not in whatever file you have open. Link related files with `[[file-stem]]`. Create a new file only when no existing one fits; use `python3 scripts/dima.py new <path> "<Title>"` or copy an existing file's frontmatter.

**Frontmatter (required on every knowledge file):**
```yaml
---
title: Human title
type: identity | experience | project | education | skill | person | preference | account | timeline | health | finance | note | core | now | meta | log
visibility: public | personal | private
updated: YYYY-MM-DD
review: 180          # days before this file counts as stale
tags: []
summary: One line. This is what index.md shows, so make it specific.
---
```

**Visibility tiers.**
- `public` — fine on a résumé or website.
- `personal` — fine for any AI tool the owner uses.
- `private` — only trusted, local or owner-run tools. Excluded from exported packs unless the owner asks for the private tier.
- For a single sensitive passage inside a less private file, wrap it: `<!-- private --> … <!-- /private -->`.

## 3. Never store

Passwords, API keys, tokens, 2FA/recovery codes, full card or bank account numbers, government ID numbers. Record *where* a credential lives ("1Password → Personal vault") and nothing more. `dima.py lint` scans for these and fails if it finds one. Don't record sensitive facts about other people beyond what helps the owner.

## 4. Refine (run on request, or when `inbox.md` has 10+ items)

1. Process `inbox.md`: merge each confirmed item into its file, ask the owner about anything ambiguous, delete rejected items. Never merge an item silently if it contradicts a stored fact — ask.
2. Check `now.md` against reality; move finished things into the right topic file or `life/timeline.md`.
3. Run `python3 scripts/dima.py lint` and fix errors. For each stale file, ask the owner one question that would refresh it.
4. Trim `core.md` back under ~700 words; it should hold only what nearly every conversation needs.
5. Run `python3 scripts/dima.py index`.
6. Add a dated entry to `changelog.md` listing what changed.
7. **Improve the system itself:** add to `_meta/LEARNINGS.md` anything you noticed about how this Dima works — a file you needed that didn't exist, a summary that misled you, a rule that caused friction. Propose (don't apply) structural changes there for the owner to approve.
8. Put open gaps you'd like the owner to fill in `_meta/questions.md`.
9. If it's a git repo, commit: `dima: refine YYYY-MM-DD — <one-line summary>`.

## 5. Owner's edits win

If a file looks hand-edited in a way that breaks these conventions, fix the format but keep their words. Never delete content the owner wrote unless they ask.
