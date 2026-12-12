#!/usr/bin/env python3
"""dima.py — maintenance tool for Dima (a folder of markdown files about you).

Standard library only, so it runs anywhere Python 3.9+ runs.

Commands
  init PATH             scaffold a new Dima from the skill's templates
  new PATH "Title"      create a file with valid frontmatter (e.g. work/experience/acme.md)
  lint                  validate frontmatter + [[links]], scan for secrets, flag stale files
  index                 regenerate index.md (the map agents read)
  status                one-screen health check: files, inbox, stale, last refine
  pack                  build a single-file context pack for chat apps (ChatGPT, Gemini, claude.ai)
  install               symlink the skill into Claude Code / Codex / Gemini CLI / Copilot

  add "fact" [--to FILE] [--section H] [--private]   add one fact (no --to: goes to inbox)
  find TERM             show every line, in every file, that mentions TERM
  forget TERM           remove those lines everywhere (asks first; --dry-run / --pick / --yes)

  import-github USER    draft project files + profile facts from public GitHub
  import-linkedin ZIP   draft experience/education from a LinkedIn data export
  drafts | accept | reject   review research drafts before they enter Dima

  session start|end|stats    session logs that the observer agent learns from
  log KIND "text"       append one event (user, agent, tool, ask, wait, fix, confused, error, milestone, note)

Run from anywhere inside Dima, or pass --dir PATH (or set DIMA_DIR).
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import shutil
import sys
from pathlib import Path

TIERS = ["public", "personal", "private"]          # ordered: each tier includes the ones before it
REQUIRED = ["title", "type", "visibility", "updated", "summary"]
TYPES = {"core", "now", "identity", "experience", "project", "education", "skill", "person",
         "preference", "account", "timeline", "health", "finance", "note", "meta", "log"}
# Files that are scaffolding, not knowledge: no frontmatter required, never packed.
SYSTEM_FILES = {"README.md", "AGENTS.md", "CLAUDE.md", "GEMINI.md", "LICENSE.md", "index.md"}
SKIP_DIRS = {".git", "dist", "node_modules", ".github", ".githooks", "scripts", "__pycache__", "_drafts", "sessions"}
CORE_WORD_BUDGET = 700
PRIVATE_BLOCK = re.compile(r"<!--\s*private\s*-->.*?<!--\s*/private\s*-->", re.S | re.I)
LINK = re.compile(r"\[\[([^\]|#]+)(?:[|#][^\]]*)?\]\]")

SECRET_PATTERNS = [
    ("password assignment", re.compile(r"(?i)\b(pass(word)?|passwd|pwd)\s*[:=]\s*\S{4,}")),
    ("API key / token", re.compile(r"\b(sk-[A-Za-z0-9_-]{16,}|sk-ant-[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{30,})")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("private key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("US SSN", re.compile(r"(?<![\d-])\d{3}-\d{2}-\d{4}(?![\d-])")),
    ("2FA / recovery code", re.compile(r"(?i)\b(recovery|backup|2fa|otp)\s*codes?\s*[:=]")),
]
CARD = re.compile(r"\b(?:\d[ -]?){13,19}\b")


# ---------------------------------------------------------------- helpers
def find_dima(explicit: str | None) -> Path:
    cands = [explicit, os.environ.get("DIMA_DIR"), os.environ.get("BRAIN_DIR")]  # BRAIN_DIR: pre-rename name
    for c in cands:
        if c:
            p = Path(c).expanduser().resolve()
            if (p / "core.md").exists():
                return p
            sys.exit(f"Dima not found at {p} (no core.md)")
    cur = Path.cwd().resolve()
    for p in [cur, *cur.parents]:
        if (p / "core.md").exists() and (p / "AGENTS.md").exists():
            return p
    for c in ("~/dima", "~/.dima", "~/brain"):
        p = Path(c).expanduser()
        if (p / "core.md").exists():
            return p.resolve()
    sys.exit("Dima not found: run inside it, pass --dir PATH, or set DIMA_DIR")


def parse(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---", 4)
    if end == -1:
        return {}, text
    meta: dict = {}
    for line in text[4:end].splitlines():
        if ":" not in line or line.lstrip().startswith("#"):
            continue
        k, v = line.split(":", 1)
        v = v.strip()
        if v.startswith("[") and v.endswith("]"):
            v = [x.strip().strip("'\"") for x in v[1:-1].split(",") if x.strip()]
        else:
            v = v.strip("'\"")
        meta[k.strip()] = v
    body = text[end + 4:].lstrip("\n")
    return meta, body


def knowledge_files(root: Path) -> list[Path]:
    out = []
    for p in sorted(root.rglob("*.md")):
        rel = p.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if len(rel.parts) == 1 and rel.name in SYSTEM_FILES:
            continue
        out.append(p)
    return out


def to_date(v) -> dt.date | None:
    try:
        return dt.date.fromisoformat(str(v))
    except ValueError:
        return None


def tier_ok(file_tier: str, max_tier: str) -> bool:
    return TIERS.index(file_tier) <= TIERS.index(max_tier)


def luhn(digits: str) -> bool:
    s, alt = 0, False
    for d in reversed(digits):
        n = int(d)
        if alt:
            n *= 2
            if n > 9:
                n -= 9
        s += n
        alt = not alt
    return s % 10 == 0


def scan_secrets(text: str) -> list[str]:
    hits = [name for name, rx in SECRET_PATTERNS if rx.search(text)]
    for m in CARD.finditer(text):
        digits = re.sub(r"\D", "", m.group())
        if 13 <= len(digits) <= 19 and luhn(digits) and not re.fullmatch(r"(\d)\1+", digits):
            hits.append("payment card number")
            break
    return hits


# ---------------------------------------------------------------- commands
def cmd_lint(root: Path, args) -> int:
    errors, warns = [], []
    files = knowledge_files(root)
    stems = {p.stem for p in files} | {p.relative_to(root).with_suffix("").as_posix() for p in files}
    today = dt.date.today()
    for p in files:
        rel = p.relative_to(root).as_posix()
        meta, body = parse(p)
        text = p.read_text(encoding="utf-8")
        for s in scan_secrets(text):
            errors.append(f"{rel}: looks like a secret ({s}) — store it in your password manager, not here")
        if args.secrets_only:
            continue
        if not meta:
            errors.append(f"{rel}: missing frontmatter")
            continue
        for k in REQUIRED:
            if not meta.get(k):
                errors.append(f"{rel}: frontmatter missing '{k}'")
        vis = meta.get("visibility")
        if vis and vis not in TIERS:
            errors.append(f"{rel}: visibility '{vis}' not in {TIERS}")
        if meta.get("type") and meta["type"] not in TYPES:
            warns.append(f"{rel}: unusual type '{meta['type']}' (known: {', '.join(sorted(TYPES))})")
        upd = to_date(meta.get("updated", ""))
        if meta.get("updated") and not upd:
            errors.append(f"{rel}: 'updated' must be YYYY-MM-DD")
        review = int(meta.get("review", 180) or 180)
        if upd and (today - upd).days > review:
            warns.append(f"{rel}: stale — last updated {upd}, review every {review}d")
        for link in LINK.findall(body):
            if link.strip() not in stems:
                warns.append(f"{rel}: broken link [[{link}]]")
        if p.name == "core.md":
            words = len(PRIVATE_BLOCK.sub("", body).split())
            if words > CORE_WORD_BUDGET:
                warns.append(f"core.md: {words} words (budget {CORE_WORD_BUDGET}) — move detail into topic files")
        if "(?)" in body and meta.get("type") not in ("meta", "log"):
            warns.append(f"{rel}: has unconfirmed facts marked (?)")
    for e in errors:
        print("ERROR ", e)
    for w in warns:
        print("warn  ", w)
    print(f"\n{len(files)} files · {len(errors)} errors · {len(warns)} warnings")
    return 1 if errors else 0


def cmd_index(root: Path, args) -> int:
    rows: dict[str, list[str]] = {}
    for p in knowledge_files(root):
        meta, _ = parse(p)
        rel = p.relative_to(root).as_posix()
        folder = rel.rsplit("/", 1)[0] if "/" in rel else "(root)"
        rows.setdefault(folder, []).append(
            f"| [{rel}]({rel}) | {meta.get('summary', '—')} | {meta.get('visibility', '?')} | {meta.get('updated', '?')} |")
    out = ["---", "title: Index", "type: meta", "visibility: public", f"updated: {dt.date.today()}",
           "summary: Auto-generated map of every file in this Dima. Do not edit by hand — run `python3 scripts/dima.py index`.",
           "---", "", "# Index", "",
           "Read `core.md` first. Then open only the files whose summary matches the task.", ""]
    for folder in sorted(rows, key=lambda f: (f != "(root)", f)):
        out += [f"## {folder}", "", "| File | Summary | Visibility | Updated |", "|---|---|---|---|", *rows[folder], ""]
    (root / "index.md").write_text("\n".join(out), encoding="utf-8")
    print(f"index.md written ({sum(len(v) for v in rows.values())} files)")
    return 0


def cmd_status(root: Path, args) -> int:
    files = knowledge_files(root)
    today = dt.date.today()
    stale, vis = [], {t: 0 for t in TIERS}
    for p in files:
        m, _ = parse(p)
        vis[m.get("visibility", "private")] = vis.get(m.get("visibility", "private"), 0) + 1
        u = to_date(m.get("updated", ""))
        if u and (today - u).days > int(m.get("review", 180) or 180):
            stale.append(p.relative_to(root).as_posix())
    inbox = root / "inbox.md"
    pending = len(re.findall(r"^- \[ \]", inbox.read_text(encoding="utf-8"), re.M)) if inbox.exists() else 0
    log = root / "changelog.md"
    last = "never"
    if log.exists():
        dates = re.findall(r"^##\s+(\d{4}-\d{2}-\d{2})", log.read_text(encoding="utf-8"), re.M)
        last = max(dates) if dates else "never"
    print(f"dima: {root}")
    print(f"files: {len(files)}  ({', '.join(f'{k} {v}' for k, v in vis.items())})")
    print(f"inbox: {pending} pending")
    nd = len(list((root / "_drafts").rglob("*.md"))) if (root / "_drafts").exists() else 0
    print(f"drafts: {nd} awaiting review" + (" (dima.py drafts)" if nd else ""))
    print(f"last changelog entry: {last}")
    print(f"stale: {len(stale)}" + ("".join(f"\n  - {s}" for s in stale)))
    return 0


PACK_ORDER = ["core.md", "now.md", "identity/", "preferences/", "work/", "education/", "life/", "people/"]


def pack_rank(rel: str) -> tuple[int, str]:
    for i, pre in enumerate(PACK_ORDER):
        if rel == pre or rel.startswith(pre):
            return i, rel
    return len(PACK_ORDER), rel


def cmd_pack(root: Path, args) -> int:
    budget_chars = args.budget * 4  # ~4 chars per token
    parts, used, dropped = [], 0, []
    files = sorted(knowledge_files(root), key=lambda p: pack_rank(p.relative_to(root).as_posix()))
    header = (f"# Personal context pack ({args.tier} tier, generated {dt.date.today()})\n\n"
              "This is background about the person you are talking to, maintained by them. "
              "Use it when it changes your answer; don't recite it back. "
              "If something here conflicts with what they say now, trust what they say now and mention Dima may need an update.\n")
    used = len(header)
    for p in files:
        rel = p.relative_to(root).as_posix()
        meta, body = parse(p)
        if rel in ("inbox.md", "changelog.md") or rel.startswith("_meta/"):
            continue
        vis = meta.get("visibility", "private")
        if vis not in TIERS or not tier_ok(vis, args.tier):
            continue
        if args.tier != "private":
            body = PRIVATE_BLOCK.sub("", body)
        body = LINK.sub(lambda m: m.group(1).replace('-', ' ').title(), body)  # [[x]] -> x for chat apps
        body = re.sub(r"\n{3,}", "\n\n", body).strip()
        chunk = f"\n\n<!-- {rel} · updated {meta.get('updated', '?')} -->\n{body}\n"
        if used + len(chunk) > budget_chars:
            dropped.append(rel)
            continue
        parts.append(chunk)
        used += len(chunk)
    out = Path(args.out) if args.out else root / "dist" / f"context-{args.tier}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(header + "".join(parts), encoding="utf-8")
    print(f"wrote {out}  (~{used // 4} tokens, {len(parts)} files)")
    if dropped:
        print("dropped for budget (raise --budget to include):\n  " + "\n  ".join(dropped))
    # Short version for 'custom instructions' boxes (ChatGPT ~1500 chars per field).
    meta, core = parse(root / "core.md")
    if tier_ok(meta.get("visibility", "private"), args.tier):
        if args.tier != "private":
            core = PRIVATE_BLOCK.sub("", core)
        core = re.sub(r"\n{3,}", "\n\n", LINK.sub(lambda m: m.group(1).replace('-', ' ').title(), core)).strip()
        short = core if len(core) <= 1500 else core[:1450].rsplit("\n", 1)[0] + "\n…(see full pack)"
        ci = out.parent / f"custom-instructions-{args.tier}.txt"
        ci.write_text(short, encoding="utf-8")
        print(f"wrote {ci}  ({len(short)} chars)")
    return 0


def cmd_new(root: Path, args) -> int:
    p = root / args.path
    if p.suffix != ".md":
        p = p.with_suffix(".md")
    if p.exists():
        sys.exit(f"{p} already exists")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        f"---\ntitle: {args.title}\ntype: {args.type}\nvisibility: {args.visibility}\n"
        f"updated: {dt.date.today()}\nreview: 180\ntags: []\nsummary: TODO one line — what this file covers\n---\n\n"
        f"# {args.title}\n\n- \n", encoding="utf-8")
    print(f"created {p.relative_to(root)} — run `dima.py index` after filling it in")
    return 0


def cmd_init(_root, args) -> int:
    dest = Path(args.path).expanduser().resolve()
    tpl = Path(__file__).resolve().parent.parent / "templates"
    if not tpl.exists():
        sys.exit(f"templates not found at {tpl}")
    if dest.exists() and any(dest.iterdir()):
        sys.exit(f"{dest} is not empty")
    shutil.copytree(tpl, dest, dirs_exist_ok=True)
    (dest / "scripts").mkdir(exist_ok=True)
    shutil.copy2(Path(__file__).resolve(), dest / "scripts" / "dima.py")
    today = str(dt.date.today())
    for p in dest.rglob("*.md"):
        p.write_text(p.read_text(encoding="utf-8").replace("{{TODAY}}", today), encoding="utf-8")
    print(f"Dima created at {dest}\nnext: cd {dest} && git init && git config core.hooksPath .githooks\n"
          f"then ask your agent: 'set up my Dima from my LinkedIn and GitHub'")
    return 0


HARNESSES = {
    "claude": "~/.claude/skills",
    "codex": "~/.codex/skills",
    "gemini": "~/.gemini/skills",
    "copilot": "~/.copilot/skills",
    "agents": "~/.agents/skills",
}


def cmd_install(_root, args) -> int:
    skill = Path(args.skill_dir).expanduser().resolve() if args.skill_dir else Path(__file__).resolve().parent.parent
    if not (skill / "SKILL.md").exists():
        sys.exit(f"no SKILL.md in {skill}")
    targets = HARNESSES if args.harness == "all" else {args.harness: HARNESSES[args.harness]}
    for name, base in targets.items():
        d = Path(base).expanduser()
        link = d / skill.name
        if args.dry_run:
            print(f"[dry-run] {name}: {link} -> {skill}")
            continue
        d.mkdir(parents=True, exist_ok=True)
        if link.is_symlink() or link.exists():
            print(f"{name}: {link} already exists, skipped")
            continue
        link.symlink_to(skill, target_is_directory=True)
        print(f"{name}: linked {link} -> {skill}")
    return 0


# ---------------------------------------------------------------- editing: add / find / forget
def today() -> str:
    return str(dt.date.today())


def searchable(root: Path, drafts: bool = True) -> list[Path]:
    files = knowledge_files(root)
    if drafts and (root / DRAFTS).exists():
        files += sorted((root / DRAFTS).rglob("*.md"))
    if (root / SESSIONS).exists():                     # forget must reach session logs too
        files += sorted((root / SESSIONS).glob("*.md"))
    return files


def bump_updated(p: Path) -> None:
    t = p.read_text(encoding="utf-8")
    if t.startswith("---\n"):
        end = t.find("\n---", 4)
        if end != -1:
            t = re.sub(r"(?m)^updated:.*$", f"updated: {today()}", t[:end], count=1) + t[end:]
            p.write_text(t, encoding="utf-8")


def log_change(root: Path, line: str) -> None:
    log = root / "changelog.md"
    if not log.exists():
        return
    t = log.read_text(encoding="utf-8")
    head = f"## {today()}\n"
    if head in t:
        t = t.replace(head, head + f"- {line}\n", 1)
    else:
        m = re.search(r"(?m)^# Changelog[^\n]*\n", t)
        pos = m.end() if m else len(t)
        t = t[:pos] + f"\n{head}- {line}\n" + t[pos:]
    log.write_text(t, encoding="utf-8")
    bump_updated(log)


def reindex(root: Path) -> None:
    with open(os.devnull, "w") as devnull:
        old, sys.stdout = sys.stdout, devnull
        try:
            cmd_index(root, None)
        finally:
            sys.stdout = old


def resolve_md(root: Path, rel: str) -> Path:
    p = root / rel
    return p if p.suffix == ".md" else p.with_suffix(".md")


def frontmatter_span(lines: list[str]) -> int:
    """Index of the closing '---' line (0 if no frontmatter)."""
    if lines and lines[0] == "---":
        for i in range(1, len(lines)):
            if lines[i] == "---":
                return i
    return 0


def cmd_find(root: Path, args) -> int:
    rx = re.compile(args.term if args.regex else re.escape(args.term), re.I)
    n = 0
    for p in searchable(root):
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if rx.search(line):
                print(f"{p.relative_to(root).as_posix()}:{i}: {line.strip()}")
                n += 1
    print(f"\n{n} match(es) for '{args.term}'")
    return 0


def cmd_add(root: Path, args) -> int:
    fact = args.fact.strip()
    fact = fact[2:].strip() if fact.startswith("- ") else fact
    hits = scan_secrets(fact)
    if hits:
        sys.exit(f"refused: that looks like a secret ({', '.join(hits)}). Store it in your password manager; "
                 f"you can record *where* it lives instead.")
    if not args.to:
        with (root / "inbox.md").open("a", encoding="utf-8") as f:
            f.write(f"- [ ] {today()} · cli · ? · {fact} · source: said\n")
        print("added to inbox.md — it gets filed into the right place at the next refine "
              "(or pass --to FILE to file it now)")
        return 0
    p = resolve_md(root, args.to)
    if not p.exists():
        sys.exit(f"{args.to} doesn't exist. Create it first: dima.py new {args.to} \"Title\"")
    lines = p.read_text(encoding="utf-8").splitlines()
    fm_end = frontmatter_span(lines)
    at = len(lines)
    if args.section:
        heads = [(i, l) for i, l in enumerate(lines) if i > fm_end and l.startswith("#")]
        match = [(i, l) for i, l in heads if args.section.lower() in l.lower()]
        if not match:
            sys.exit(f"no heading matching '{args.section}' in {args.to}. Headings: " +
                     "; ".join(l for _, l in heads))
        i, h = match[0]
        level = len(h) - len(h.lstrip("#"))
        at = next((j for j, l in heads if j > i and len(l) - len(l.lstrip("#")) <= level), len(lines))
        floor = i + 1
    else:
        floor = fm_end + 1
    while at > floor and not lines[at - 1].strip():
        at -= 1
    bullet = f"- {fact}"
    block = ["<!-- private -->", bullet, "<!-- /private -->"] if args.private else [bullet]
    if at > floor and lines[at - 1].strip() == "-":       # fill an empty template bullet
        lines[at - 1:at] = block
    else:
        lines[at:at] = block
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    bump_updated(p)
    rel = p.relative_to(root).as_posix()
    log_change(root, f"Added a fact to {rel}")
    reindex(root)
    print(f"added to {rel}" + (f" under '{args.section}'" if args.section else ""))
    return 0


def cmd_forget(root: Path, args) -> int:
    rx = re.compile(args.term if args.regex else re.escape(args.term), re.I)
    LOGS = {"changelog.md"}            # history lines get the term redacted, not the whole line deleted
    items, fm_hits, whole = [], [], set()
    for p in searchable(root):
        if p.name == "index.md":
            continue
        meta, _ = parse(p)
        if p.name not in LOGS and (rx.search(p.stem.replace("-", " ")) or rx.search(p.stem) or rx.search(str(meta.get("title", "")))):
            items.append(("file", p, None, meta.get("title", p.stem)))
            whole.add(p)
    for p in searchable(root):
        if p.name == "index.md" or p in whole:
            continue
        lines = p.read_text(encoding="utf-8").splitlines()
        fm_end = frontmatter_span(lines)
        for i, line in enumerate(lines):
            if rx.search(line):
                if 0 < i < fm_end:
                    fm_hits.append((p, line))
                else:
                    items.append(("redact" if p.name in LOGS else "line", p, i, line))
    if not items and not fm_hits:
        print(f"nothing in Dima mentions '{args.term}'")
        return 0
    verb = {"file": "delete file", "line": "delete line", "redact": "redact in"}
    for n, (kind, p, i, text) in enumerate(items, 1):
        loc = p.relative_to(root).as_posix() + (f":{i + 1}" if i is not None else "")
        print(f"[{n}] {verb[kind]:11} {loc}  {text.strip()}")
    for p, line in fm_hits:
        print(f"[header]      {p.relative_to(root).as_posix()}  {line.strip()}  ← rewrite by hand or ask your agent")
    if args.dry_run or not items:
        return 0
    if args.yes:
        chosen = set(range(1, len(items) + 1))
    elif args.pick:
        chosen = {int(x) for x in args.pick.split(",") if x.strip().isdigit()}
    else:
        if not sys.stdin.isatty():
            sys.exit("\nnon-interactive: re-run with --yes (everything listed) or --pick 1,3")
        ans = input("\nRemove which? [a]ll, numbers like 1,3, or Enter to cancel: ").strip().lower()
        if not ans:
            print("cancelled")
            return 0
        chosen = set(range(1, len(items) + 1)) if ans in ("a", "all") else {int(x) for x in ans.split(",") if x.strip().isdigit()}
    files_deleted, edits = 0, {}
    for n, (kind, p, i, _) in enumerate(items, 1):
        if n not in chosen:
            continue
        if kind == "file":
            p.unlink(); files_deleted += 1
        else:
            edits.setdefault(p, []).append((kind, i))
    lines_changed = 0
    for p, ops in edits.items():
        lines = p.read_text(encoding="utf-8").splitlines()
        for kind, i in sorted(ops, key=lambda o: o[1], reverse=True):
            if kind == "redact":
                lines[i] = rx.sub("[removed]", lines[i])
            else:
                del lines[i]
            lines_changed += 1
        p.write_text("\n".join(lines) + "\n", encoding="utf-8")
        bump_updated(p)
    prune_empty(root / DRAFTS)
    # The changelog records THAT something was removed, never WHAT — otherwise forgetting would be pointless.
    log_change(root, f"Forgot something at owner's request: {files_deleted} file(s) deleted, {lines_changed} line(s) removed or redacted")
    reindex(root)
    print(f"\ndeleted {files_deleted} file(s), removed/redacted {lines_changed} line(s); index rebuilt.")
    print("Note: git history still has the old text. If it was pushed and is sensitive, see references/editing.md → 'Erase from history'.")
    if (root / "dist").exists():
        print("Re-run `dima.py pack` so exported packs drop it too.")
    return 0


# ---------------------------------------------------------------- drafts (research lands here first)
DRAFTS = "_drafts"


def write_draft(root: Path, rel: str, meta: dict, body: str) -> Path:
    p = root / DRAFTS / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    fm = ["---"] + [f"{k}: {('[' + ', '.join(v) + ']') if isinstance(v, list) else v}" for k, v in meta.items()] + ["---", ""]
    p.write_text("\n".join(fm) + "\n" + body.rstrip() + "\n", encoding="utf-8")
    return p


def inbox_add(root: Path, target: str, fact: str, source: str) -> None:
    fact = re.sub(r"\s+", " ", fact).strip()
    with (root / "inbox.md").open("a", encoding="utf-8") as f:
        f.write(f"- [ ] {today()} · import · {target} · {fact} · source: {source}\n")


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60] or "item"


def draft_paths(root: Path, items: list[str], all_: bool) -> list[Path]:
    base = root / DRAFTS
    if all_:
        return sorted(base.rglob("*.md")) if base.exists() else []
    out = []
    for it in items:
        it = it.removeprefix(DRAFTS + "/")
        p = resolve_md(base, it)
        if not p.exists():
            print(f"no draft {it}")
            continue
        out.append(p)
    return out


def prune_empty(base: Path) -> None:
    if not base.exists():
        return
    for d in sorted((d for d in base.rglob("*") if d.is_dir()), key=lambda d: len(d.parts), reverse=True):
        if not any(d.iterdir()):
            d.rmdir()
    if not any(base.iterdir()):
        base.rmdir()


def cmd_drafts(root: Path, args) -> int:
    base = root / DRAFTS
    files = sorted(base.rglob("*.md")) if base.exists() else []
    if not files:
        print("no drafts")
        return 0
    for p in files:
        rel = p.relative_to(base).as_posix()
        meta, _ = parse(p)
        clash = "  ⚠ already exists in Dima — merge instead of accept" if (root / rel).exists() else ""
        print(f"{rel}\n    {meta.get('summary', '')}{clash}")
    print(f"\n{len(files)} draft(s). Keep: dima.py accept PATH… (or --all) · Drop: dima.py reject PATH… (or --all)")
    return 0


def cmd_accept(root: Path, args) -> int:
    base, moved = root / DRAFTS, []
    for p in draft_paths(root, args.paths, args.all):
        rel = p.relative_to(base).as_posix()
        dest = root / rel
        if dest.exists():
            print(f"skip {rel}: already in Dima — ask your agent to merge, or edit by hand, then reject the draft")
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(p), dest)
        bump_updated(dest)
        moved.append(rel)
    prune_empty(base)
    if moved:
        log_change(root, f"Accepted {len(moved)} draft(s): {', '.join(moved)}")
        reindex(root)
    print(f"accepted {len(moved)}" + ("".join(f"\n  + {m}" for m in moved)))
    return 0


def cmd_reject(root: Path, args) -> int:
    ps = draft_paths(root, args.paths, args.all)
    for p in ps:
        p.unlink()
    prune_empty(root / DRAFTS)
    print(f"deleted {len(ps)} draft(s)")
    return 0


# ---------------------------------------------------------------- importers (the research bootstrap)
def http_json(url: str):
    import json
    import urllib.request
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "dima"})
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if tok:
        req.add_header("Authorization", f"Bearer {tok}")
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def readme_excerpt(md: str, limit: int = 600) -> str:
    keep = []
    for line in md.splitlines():
        s = line.strip()
        if not s or s.startswith(("#", "![", "[![", "<", "```", "|", "---")):
            if keep and not s:
                break
            continue
        keep.append(s)
        if sum(len(k) for k in keep) > limit:
            break
    text = " ".join(keep)
    return (text[:limit].rsplit(" ", 1)[0] + "…") if len(text) > limit else text


def cmd_import_github(root: Path, args) -> int:
    import base64
    import urllib.error
    user = args.user.rstrip("/").split("/")[-1].lstrip("@")
    src = f"github.com/{user}"
    try:
        prof = http_json(f"https://api.github.com/users/{user}")
        repos = http_json(f"https://api.github.com/users/{user}/repos?per_page=100&sort=pushed")
    except urllib.error.HTTPError as e:
        sys.exit(f"GitHub API error {e.code} for '{user}' (rate limited? set GITHUB_TOKEN)")
    except urllib.error.URLError as e:
        sys.exit(f"can't reach api.github.com: {e.reason}")
    inbox_add(root, "identity/online-presence.md", f"GitHub: {src} ({prof.get('public_repos', 0)} public repos)", src)
    for key, label, target in [("name", "Name on GitHub", "identity/profile.md"),
                               ("bio", "GitHub bio", "core.md"),
                               ("location", "Location on GitHub", "identity/profile.md"),
                               ("company", "Company on GitHub", "work/career-summary.md"),
                               ("blog", "Website", "identity/online-presence.md"),
                               ("twitter_username", "X/Twitter handle", "identity/online-presence.md")]:
        if prof.get(key):
            inbox_add(root, target, f"{label}: {prof[key]}", src)
    own = [r for r in repos if args.include_forks or not r.get("fork")]
    langs: dict[str, int] = {}
    for r in own:
        if r.get("language"):
            langs[r["language"]] = langs.get(r["language"], 0) + 1
    if langs:
        inbox_add(root, "work/skills.md", "Languages across public GitHub repos: " +
                  ", ".join(f"{k} ({v})" for k, v in sorted(langs.items(), key=lambda kv: -kv[1])), src)
    own.sort(key=lambda r: (r.get("stargazers_count", 0), r.get("pushed_at", "")), reverse=True)
    made, existing = [], {p.stem for p in knowledge_files(root)}
    for r in own[: args.max]:
        excerpt = ""
        try:
            rd = http_json(f"https://api.github.com/repos/{user}/{r['name']}/readme")
            excerpt = readme_excerpt(base64.b64decode(rd.get("content", "")).decode("utf-8", "ignore"))
        except Exception:
            pass
        desc = (r.get("description") or excerpt or "").strip()
        pushed = (r.get("pushed_at") or "")[:7]
        status = "archived" if r.get("archived") else f"last pushed {pushed} — idea | building | shipped | paused? (?)"
        stack = ", ".join(x for x in [r.get("language") or "", *r.get("topics", [])] if x) or "?"
        body = (f"# {r['name']}\n\n- Status: {status}\n- What it does: {desc or '(?)'}\n- Stack: {stack}\n"
                f"- Links: {r['html_url']}" + (f" · {r['homepage']}" if r.get("homepage") else "") +
                f"\n- Stars: {r.get('stargazers_count', 0)}\n")
        if excerpt and excerpt != desc:
            body += f"\n## From the README\n> {excerpt}\n"
        body += f"\n_Imported from GitHub on {today()}. Fix anything wrong, add why you built it, then accept._\n"
        rel = f"work/projects/{slug(r['name'])}.md"
        summ = (desc[:130] + ("…" if len(desc) > 130 else "")) if desc else f"GitHub repo {r['name']} (?)"
        write_draft(root, rel, {"title": r["name"], "type": "project", "visibility": "public", "updated": today(),
                                "review": 180, "tags": ["project", "github"] + ([slug(r["language"])] if r.get("language") else []),
                                "summary": summ.replace(":", " -")}, body)
        made.append(rel + ("  (a file with this name already exists — merge)" if slug(r["name"]) in existing else ""))
    print(f"GitHub {src}: {len(made)} project draft(s), profile facts sent to inbox.md")
    for m in made:
        print("  draft:", m)
    print("next: dima.py drafts → accept/reject; refine merges the inbox")
    return 0


def read_export_csv(src: Path, name: str) -> list[dict]:
    import csv
    import io
    import zipfile
    data = None
    if src.is_file() and zipfile.is_zipfile(src):
        with zipfile.ZipFile(src) as z:
            for n in z.namelist():
                if Path(n).name.lower() == name.lower():
                    data = z.read(n).decode("utf-8-sig", "ignore")
                    break
    elif src.is_dir():
        for p in src.rglob("*.csv"):
            if p.name.lower() == name.lower():
                data = p.read_text(encoding="utf-8-sig", errors="ignore")
                break
    if not data:
        return []
    lines = data.splitlines()
    start = next((i for i, l in enumerate(lines)            # skip LinkedIn's "Notes:" preambles
                  if "," in l and '"' not in l and all(len(f) < 40 for f in l.split(","))), 0)
    return list(csv.DictReader(io.StringIO("\n".join(lines[start:]))))


def col(row: dict, *names: str) -> str:
    low = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
    for n in names:
        if low.get(n.lower()):
            return low[n.lower()]
    return ""


def cmd_import_linkedin(root: Path, args) -> int:
    src = Path(args.path).expanduser()
    if not src.exists():
        sys.exit(f"{src} not found — pass the LinkedIn data-export .zip or its unzipped folder")
    tag = "LinkedIn export"
    made, seen = [], {}
    for row in read_export_csv(src, "Positions.csv"):
        company, title = col(row, "Company Name", "Company"), col(row, "Title")
        if not company:
            continue
        start, end = col(row, "Started On", "Start Date"), col(row, "Finished On", "End Date") or "present"
        base = slug(company)
        seen[base] = seen.get(base, 0) + 1
        rel = f"work/experience/{base}.md" if seen[base] == 1 else f"work/experience/{base}-{slug(title)}.md"
        desc = col(row, "Description")
        bullets = "\n".join(f"- {d.strip(' -•*')}" for d in re.split(r"\n|•", desc) if d.strip(" -•*")) or "- "
        body = (f"# {company} — {title}\n\n- Dates: {start} → {end}\n- Location: {col(row, 'Location') or '?'}\n\n"
                f"## What I did (from LinkedIn)\n{bullets}\n\n## Results (numbers I can defend)\n- \n\n"
                f"_Imported from {tag} on {today()}._\n")
        write_draft(root, rel, {"title": f"{company} — {title}", "type": "experience", "visibility": "public",
                                "updated": today(), "review": 180, "tags": ["work", "linkedin"],
                                "summary": f"{title} at {company}, {start} – {end}".replace(":", " -")}, body)
        made.append(rel)
    for row in read_export_csv(src, "Education.csv"):
        school = col(row, "School Name", "School")
        if not school:
            continue
        degree = col(row, "Degree Name", "Degree")
        start, end = col(row, "Start Date"), col(row, "End Date")
        rel = f"education/{slug(school)}.md"
        body = (f"# {school}\n\n- Degree: {degree or '(?)'}\n- Dates: {start} → {end}\n"
                f"- Notes: {col(row, 'Notes') or ''}\n- Activities: {col(row, 'Activities') or ''}\n\n"
                f"_Imported from {tag} on {today()}._\n")
        write_draft(root, rel, {"title": f"{school} — {degree}".strip(" —"), "type": "education", "visibility": "public",
                                "updated": today(), "review": 365, "tags": ["education", "linkedin"],
                                "summary": f"{degree or 'Studies'} at {school}, {start} – {end}".replace(":", " -")}, body)
        made.append(rel)
    for row in read_export_csv(src, "Projects.csv"):
        t = col(row, "Title", "Name")
        if not t:
            continue
        rel = f"work/projects/{slug(t)}.md"
        body = (f"# {t}\n\n- Status: (?)\n- What it does: {col(row, 'Description') or '(?)'}\n"
                f"- Dates: {col(row, 'Started On')} → {col(row, 'Finished On')}\n- Links: {col(row, 'Url', 'URL')}\n\n"
                f"_Imported from {tag} on {today()}._\n")
        write_draft(root, rel, {"title": t, "type": "project", "visibility": "public", "updated": today(),
                                "review": 180, "tags": ["project", "linkedin"],
                                "summary": (col(row, "Description")[:130] or t).replace(":", " -")}, body)
        made.append(rel)
    n_inbox = 0
    skills = [col(r, "Name", "Skill") for r in read_export_csv(src, "Skills.csv")]
    if any(skills):
        inbox_add(root, "work/skills.md", "LinkedIn skills: " + ", ".join(s for s in skills if s), tag); n_inbox += 1
    for r in read_export_csv(src, "Profile.csv")[:1]:
        for name, target in [("Headline", "core.md"), ("Summary", "work/career-summary.md"),
                             ("Geo Location", "identity/profile.md"), ("Websites", "identity/online-presence.md"),
                             ("Twitter Handles", "identity/online-presence.md")]:
            v = col(r, name)
            if v:
                inbox_add(root, target, f"LinkedIn {name.lower()}: {v[:500]}", tag); n_inbox += 1
    for fname, target, fmt in [("Languages.csv", "identity/profile.md", lambda r: f"Language: {col(r, 'Name')} ({col(r, 'Proficiency')})"),
                               ("Certifications.csv", "work/skills.md", lambda r: f"Certification: {col(r, 'Name')} — {col(r, 'Authority')} ({col(r, 'Started On')})"),
                               ("Publications.csv", "work/publications.md", lambda r: f"Publication: {col(r, 'Name')} — {col(r, 'Publisher')} ({col(r, 'Published On')}) {col(r, 'Url')}"),
                               ("Honors.csv", "work/career-summary.md", lambda r: f"Honor: {col(r, 'Title')} ({col(r, 'Issued On')})")]:
        for r in read_export_csv(src, fname):
            inbox_add(root, target, fmt(r), tag); n_inbox += 1
    if args.url:
        inbox_add(root, "identity/online-presence.md", f"LinkedIn: {args.url}", "said"); n_inbox += 1
    print(f"LinkedIn: {len(made)} draft(s), {n_inbox} inbox item(s)")
    for m in made:
        print("  draft:", m)
    print("Ignored on purpose: address, birth date, phone, email, connections, messages.")
    print("next: dima.py drafts → accept/reject; refine merges the inbox")
    return 0


# ---------------------------------------------------------------- session log (feeds the observer)
SESSIONS = "_meta/sessions"
KINDS = ["user", "agent", "tool", "ask", "wait", "fix", "confused", "error", "milestone", "note"]


def current_session(root: Path, start: bool = True, goal: str = "") -> Path | None:
    d = root / SESSIONS
    cur = d / ".current"
    if cur.exists():
        p = d / cur.read_text().strip()
        if p.exists():
            return p
    if not start:
        return None
    d.mkdir(parents=True, exist_ok=True)
    n = len(list(d.glob(f"{today()}-*.md"))) + 1
    p = d / f"{today()}-{n}.md"
    p.write_text(f"---\ntitle: Session {today()} #{n}\ntype: log\nvisibility: private\nupdated: {today()}\nreview: 3650\n"
                 f"tags: [session]\nsummary: Session log for the observer — {goal or 'no goal given'}\n---\n\n"
                 f"# Session {today()} #{n}\n\nGoal: {goal or '—'}\n\n"
                 "Format: `- HH:MM:SS · kind · text [· words=N]`. User events are short gists, not verbatim personal details.\n\n",
                 encoding="utf-8")
    cur.write_text(p.name)
    return p


def cmd_session(root: Path, args) -> int:
    if args.action == "start":
        cur = root / SESSIONS / ".current"
        if cur.exists():
            cur.unlink()
        p = current_session(root, goal=args.goal or "")
        print(f"session started: {p.relative_to(root)}")
        return 0
    p = current_session(root, start=False)
    if not p:
        print("no active session")
        return 0
    events = re.findall(r"^- (\d\d:\d\d:\d\d) · (\w+) · (.*)$", p.read_text(encoding="utf-8"), re.M)
    if args.action == "end":
        (root / SESSIONS / ".current").unlink()
        print(f"session ended: {p.relative_to(root)}")
    if not events:
        print("no events logged")
        return 0
    t = [dt.datetime.strptime(e[0], "%H:%M:%S") for e in events]
    mins = max(0, (t[-1] - t[0]).total_seconds()) / 60
    counts = {k: sum(1 for e in events if e[1] == k) for k in KINDS}
    words = sum(int(m) for e in events if e[1] == "user" for m in re.findall(r"words=(\d+)", e[2]))
    first_ms = next((e[0] for e in events if e[1] == "milestone"), None)
    print(f"{p.relative_to(root)}: {len(events)} events over {mins:.0f} min")
    print("  " + " · ".join(f"{k} {v}" for k, v in counts.items() if v))
    print(f"  user typed ~{words} words · first milestone at {first_ms or '—'}")
    print(f"  friction signals: {counts['ask']} questions to user, {counts['wait']} waits, {counts['fix']} corrections, "
          f"{counts['confused']} confusions, {counts['error']} errors")
    return 0


def cmd_log(root: Path, args) -> int:
    p = current_session(root)
    text = re.sub(r"\s+", " ", args.text).strip()
    if scan_secrets(text):
        sys.exit("refused: looks like a secret")
    line = f"- {dt.datetime.now().strftime('%H:%M:%S')} · {args.kind} · {text}" + (f" · words={args.words}" if args.words else "")
    with p.open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    return 0


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", help="path to Dima (default: DIMA_DIR, cwd upwards, ~/dima)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("lint"); s.add_argument("--secrets-only", action="store_true")
    sub.add_parser("index")
    sub.add_parser("status")
    s = sub.add_parser("pack")
    s.add_argument("--tier", choices=TIERS, default="personal")
    s.add_argument("--budget", type=int, default=12000, help="approx token budget (default 12000)")
    s.add_argument("--out")
    s = sub.add_parser("new")
    s.add_argument("path"); s.add_argument("title")
    s.add_argument("--type", default="note"); s.add_argument("--visibility", choices=TIERS, default="personal")
    s = sub.add_parser("find", help="search every file, drafts included")
    s.add_argument("term"); s.add_argument("--regex", action="store_true")
    s = sub.add_parser("add", help="add one fact (to a file, or to the inbox)")
    s.add_argument("fact"); s.add_argument("--to", help="file, e.g. people/sam.md")
    s.add_argument("--section", help="heading to add under, e.g. 'Results'")
    s.add_argument("--private", action="store_true", help="wrap in a private block")
    s = sub.add_parser("forget", help="remove every line mentioning TERM, everywhere")
    s.add_argument("term"); s.add_argument("--regex", action="store_true")
    s.add_argument("--dry-run", action="store_true"); s.add_argument("--yes", action="store_true")
    s.add_argument("--pick", help="comma-separated numbers from the listing")
    sub.add_parser("drafts", help="list research drafts awaiting review")
    for name in ("accept", "reject"):
        s = sub.add_parser(name); s.add_argument("paths", nargs="*"); s.add_argument("--all", action="store_true")
    s = sub.add_parser("import-github", help="draft project files + profile facts from a public GitHub profile")
    s.add_argument("user"); s.add_argument("--max", type=int, default=10); s.add_argument("--include-forks", action="store_true")
    s = sub.add_parser("import-linkedin", help="draft experience/education from a LinkedIn data export")
    s.add_argument("path"); s.add_argument("--url", help="your public LinkedIn URL")
    s = sub.add_parser("log", help="append an event to the current session log (for the observer)")
    s.add_argument("kind", choices=KINDS); s.add_argument("text"); s.add_argument("--words", type=int)
    s = sub.add_parser("session", help="start / end / stats for session logs")
    s.add_argument("action", choices=["start", "end", "stats"]); s.add_argument("--goal")
    s = sub.add_parser("init"); s.add_argument("path")
    s = sub.add_parser("install")
    s.add_argument("--harness", choices=[*HARNESSES, "all"], default="all")
    s.add_argument("--skill-dir"); s.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if args.cmd in ("init", "install"):
        sys.exit({"init": cmd_init, "install": cmd_install}[args.cmd](None, args))
    root = find_dima(args.dir)
    cmds = {"lint": cmd_lint, "index": cmd_index, "status": cmd_status, "pack": cmd_pack, "new": cmd_new,
            "find": cmd_find, "add": cmd_add, "forget": cmd_forget, "drafts": cmd_drafts, "accept": cmd_accept,
            "reject": cmd_reject, "import-github": cmd_import_github, "import-linkedin": cmd_import_linkedin,
            "log": cmd_log, "session": cmd_session}
    sys.exit(cmds[args.cmd](root, args))


if __name__ == "__main__":
    main()
