# Refine procedure

Goal: leave Dima more accurate, smaller where it should be small, and better structured than you found it — with the owner approving anything non-obvious.

## 0. Orient (1 minute)
- `python3 scripts/dima.py status` — note inbox count, stale files, last refine date.
- Read `_meta/LEARNINGS.md` → "Proposed changes" so you don't re-propose what's pending.

## 1. Process the inbox
For each unchecked item in `inbox.md`:
- **Clear and consistent** with the target file → merge it, bump `updated:`.
- **Contradicts** a stored fact → ask the owner which is true. Keep history if useful ("previously…").
- **Inferred / low confidence** → ask, or merge with `(?)`.
- **Not durable** → delete.
Then delete processed lines (git history keeps them).

Batch questions: ask at most 5 at a time, as a numbered list the owner can answer in one message.

## 2. Refresh `now.md`
Anything finished or older than its window moves to the right topic file or a `life/timeline.md` row. `now.md` should only describe the present.

## 3. Lint and staleness
- `python3 scripts/dima.py lint`. Fix every ERROR (a secret found → remove it and tell the owner to rotate it if it was ever committed/pushed).
- For each stale file, ask one targeted question ("Still at Acme? Anything new you've built there?").
- Resolve `(?)` facts by asking; remove the marker once confirmed.

## 4. Keep core small
`core.md` holds only what nearly every conversation needs: name, current role and city, one-line background, top goals, top working preferences, pointers. If it's over ~700 words, push detail into topic files and leave a link.

## 5. Re-index and log
- `python3 scripts/dima.py index`
- Add to `changelog.md` (newest first):
  ```
  ## 2026-12-18
  - Merged 7 inbox items (new project at work, new contact Priya, apartment move)
  - Resolved: undergrad major; a conflicting metric on the résumé → 92%
  - core.md trimmed 820 → 640 words
  ```

## 6. Improve the system (the self-refining part)
Write to `_meta/LEARNINGS.md`:
- **Observations** — concrete friction from this and recent sessions. Examples: "Needed writing samples for a cover letter; no file has them." "`people/` has 30 files with near-empty summaries; index is noisy." "Owner keeps correcting tone — communication prefs are thin."
- **Proposed changes** — specific and reversible: "Add `preferences/writing-voice.md` with 3 samples." "Split `work/experience/acme.md` into role + `work/projects/acme-search-engine.md`." "Lower `review` on `now.md` to 14 days."
- After the owner approves, apply, and move the item to **Applied** with the date.
- **Worth sending upstream** — improvements to the skill itself (template, script, rules) that would help every user. The owner can open an issue/PR on the skill's repo.

Don't restructure without approval. Don't rewrite the owner's prose for style.

## 7. Gaps
Rewrite `_meta/questions.md` with the 5–10 questions whose answers would most improve future help. Prefer questions about things that change answers (preferences, current work, key people) over trivia.

## 8. Commit
If it's a git repo: `git add -A && git commit -m "dima: refine YYYY-MM-DD — <summary>"`. Push only if asked.
