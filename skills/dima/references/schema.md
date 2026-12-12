# Dima schema

## Folder layout

| Path | Holds | Default tier |
|---|---|---|
| `core.md` | Always-load summary, ≤ ~700 words | personal |
| `now.md` | What's true this month | personal |
| `index.md` | Generated map (don't hand-edit) | public |
| `identity/` | profile, values-and-goals | personal |
| `identity/online-presence.md` | Public profiles and handles | public |
| `work/career-summary.md` | One-page career story | public |
| `work/experience/<company>.md` | One file per role | public, with private blocks |
| `work/projects/<project>.md` | Side and work projects | public or personal |
| `work/skills.md`, `work/publications.md` | Résumé material | public |
| `education/<school>.md` | One per school/degree | public |
| `preferences/` | communication, work-style, tools-and-stack (one line per tool you prefer — no app data), writing-voice | personal |
| `people/<name>.md` | One per person | private (personal for professional contacts) |
| `life/timeline.md` | Journey, one row per event | personal |
| `life/health.md`, `life/finance.md` | Optional, owner-written | private |
| `inbox.md`, `changelog.md` | System logs | private |
| `_meta/LEARNINGS.md`, `_meta/questions.md` | Self-refinement | private |

Add folders freely (e.g. `hobbies/`, `travel/`, `health/`). Anything not listed is still indexed and packed by tier.

## Frontmatter

```yaml
---
title: Acme Robotics — Founding ML Engineer
type: experience        # core | now | identity | experience | project | education | skill | person |
                        # preference | account | timeline | health | finance | note | meta | log
visibility: public      # public | personal | private
updated: 2026-12-11     # YYYY-MM-DD, bump on every meaningful edit
review: 180             # days until the file counts as stale (30 for now.md, 365 for history)
tags: [work, resume]
summary: First ML hire at a warehouse-robotics startup — grasp-planning model, data pipeline, eval harness.
---
```

- `summary` is the single most important field: it's all an agent sees in `index.md` when deciding what to open. Name the specific things inside.
- `review` drives staleness in `lint` and `status`.

## Visibility tiers

| Tier | Meaning | In packs |
|---|---|---|
| `public` | Fine on a résumé or website | all tiers |
| `personal` | Fine for any AI tool the owner uses | `personal`, `private` |
| `private` | Trusted/local tools only | `private` only |

Inline: wrap a sensitive passage in a less-private file with `<!-- private -->` … `<!-- /private -->`. It's stripped from `public` and `personal` packs.

## Fact style

- One fact per bullet. Date it when time matters: `- Moved to Denver (2026-12-01)`.
- Unconfirmed: suffix `(?)`. `lint` lists these so refine can resolve them.
- History over deletion for life facts: `- Lives in Denver (previously Chicago)`. But when the owner says *forget*, delete fully.
- Links: `[[file-stem]]` (e.g. `[[acme]]`). `lint` warns on broken links; `pack` flattens them to plain text.

## Out of scope

App data: email or chat contents, tickets, calendar entries, documents, transactions, account inventories, app settings. Dima keeps the distilled fact about the person ("shipped X", "prefers Y"), never the app records behind it.

## Never store

Passwords, API keys, tokens, 2FA/recovery codes, full card or bank account numbers, SSNs or other government ID numbers, private keys. Write the location instead ("1Password → Personal"). The pre-commit hook and CI run `dima.py lint --secrets-only` / `lint`.
