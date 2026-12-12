# Editing Dima: add, change, forget, undo

Every change should take one sentence from the user, or one command if they're at a terminal.

## Add

| Way | Example |
|---|---|
| Tell any agent | "remember I'm vegetarian", "add Priya — my manager at Acme" |
| CLI, filed now | `dima.py add "Vegetarian" --to preferences/food.md` |
| CLI, under a heading | `dima.py add "Cut p95 latency 40%" --to work/experience/acme.md --section Results` |
| CLI, private passage | `dima.py add "Salary target 220k" --to now.md --private` |
| CLI, unsure where | `dima.py add "Started learning Rust"` → goes to `inbox.md`, filed at the next refine |
| New subject | `dima.py new people/priya.md "Priya Shah" --type person --visibility private` |
| By hand | edit the markdown; run `dima.py index` afterwards |

`add` refuses anything that looks like a secret, fills an empty template bullet if there is one, bumps `updated:`, logs the change and re-indexes.

## Change

A fact often appears in more than one place (the experience file, `core.md`, `now.md`, the timeline). So:
1. `dima.py find "<old fact keyword>"`
2. Fix every hit. Keep history where it's useful: `- Lives in Denver (previously Chicago)`.
3. Bump `updated:` on each touched file (agents do this; `add`/`forget` do it automatically).

## Forget

```bash
dima.py forget "Acme"            # numbered list of every matching line, then asks which to remove
dima.py forget "Acme" --dry-run  # just show
dima.py forget "Acme" --pick 1,3 # remove those
dima.py forget "Acme" --yes      # remove all
```
- Searches every file, including inbox, changelog and drafts.
- Lines inside frontmatter (`summary:`, `title:`) show as `[header]` for you to rewrite, since deleting them would break the file.
- The changelog says *that* N lines were removed, never *what*.
- Files whose name or title matches (e.g. `work/experience/acme.md`) are offered for deletion as a whole. Elsewhere the matching lines are deleted, and changelog lines are redacted to `[removed]`, so the record of other changes survives.
- Re-run `pack` so exported files drop it too, and re-upload them wherever you've placed them (Projects, GPTs, Gems).

### Erase from history (sensitive + already pushed)
Git keeps old versions. If something sensitive was committed:
1. If it's a credential, **rotate it first**. That's the real fix.
2. Rewrite history: `pip install git-filter-repo`, then `git filter-repo --replace-text <(echo 'the sensitive text==>[removed]')`, then `git push --force`.
3. Every other clone must re-clone. GitHub may keep cached views for a while; contact GitHub support for full removal.

## Change who can see it

- Whole file: set `visibility: private` (or `personal` / `public`).
- One passage: wrap it in `<!-- private -->` … `<!-- /private -->`.

## Undo

- Not committed: `git diff` and `git checkout -- <file>` (or `git restore`).
- Committed: `git log --oneline -5`, then `git revert <sha>`.
- Agents commit one logical change per commit (`dima: …`) so that undo stays clean.
