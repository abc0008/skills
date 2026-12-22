#!/usr/bin/env python3
"""gate.py - drives a goal through measured loops and keeps the record.

Standard library only. State lives in .gates/ in the project:
  contract.json   the goal, the decisions behind it, and its gates (you write this)
  learnings.md    what the work has taught so far (kept from goal to goal)
  log.md          one entry per loop, written by this script
  STATUS.md       where things stand, written by this script
  ledger.jsonl    append-only record the other files are made from
  verdicts/ evidence/ objects/ bin/

Set up
  init TEMPLATE [--archive]     start a goal; --archive files the previous one away
  setup [--remove]              install the hooks, subagents and workflows in .claude/
  lock --reason R               check the contract and freeze it
  unlock --reason R             open it again to change a rule
  prove                         every gate must fail on a case it should reject
  access [--grant | --revoke]   list every permission the build needs, for one approval

Climb
  run --by NAME --approach A --tried T [--final]
                                measure this version; NAME is who built it
  look --gate G --evidence FILE --saw S --result PASS|FAIL
                                record what you saw in the running result
  restore best|baseline|LOOP    put the artifact files back to that version
  diff                          changes since the baseline
  learn TEXT                    add one line to learnings.md
  decide QUESTION --choice C --why W
                                record a call you made yourself instead of stopping to ask
  replan --notes N              after going back to the planner

Finish
  brief                         the reviewer's brief: criteria and paths only
  verdict FILE                  record an independent review (JSON)
  approve --gate G --by B --words W
  block --reason R --needs N | pause --reason R | resume
  extend --loops N --by B --words W
  status

Exit codes: 0 fine or complete, 1 keep going, 2 usage or contract problem,
3 stopped (budget used, blocked or paused).

Check commands exit 0 for pass and 1 for "found a defect". Any other code means
the check itself broke: no pass, and no loop used. Set "fail_codes" when a tool
differs (make uses 2; pytest uses 2 when a module does not exist yet).
"""
import argparse
import datetime
import difflib
import fnmatch
import glob
import hashlib
import json
import os
import re
import shutil
import statistics
import subprocess
import sys

ROOT = os.path.realpath(os.environ.get("GATES_ROOT") or os.getcwd())
DIR = os.path.join(ROOT, ".gates")
P = {n: os.path.join(DIR, n) for n in ("contract.json", "ledger.jsonl", "log.md", "learnings.md", "STATUS.md",
                                       "verdicts", "evidence", "objects", "bin", "session.json", "swap.json",
                                       "granted.json")}
HERE = os.path.dirname(os.path.abspath(__file__))
KINDS = ("check", "score", "look", "review", "human")
SEVERITIES = ("blocker", "major", "minor")
SKIP = {".gates", ".git", "node_modules", "__pycache__", ".venv", "venv", ".next", ".pytest_cache", ".mypy_cache"}
DEFAULT_LOOPS, DEFAULT_PATIENCE = 12, 3
MAX_FILES, MAX_BYTES = 5000, 200_000_000


def die(msg, code=2):
    print(msg, file=sys.stderr)
    sys.exit(code)


def norm(name):
    return re.sub(r"[^a-z0-9]+", "", str(name).lower())


def tail(text, n=600):
    return text[-n:]


def read(path, default=""):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def load_contract():
    if not os.path.exists(P["contract.json"]):
        die("No goal here yet. Start with: gate.py init TEMPLATE")
    try:
        return json.loads(read(P["contract.json"]))
    except json.JSONDecodeError as e:
        die(f"contract.json is not valid JSON: {e}")


def events(kind=None):
    rows = [dict(json.loads(x), n=i) for i, x in enumerate(read(P["ledger.jsonl"]).splitlines())]
    return rows if kind is None else [r for r in rows if r["event"] == kind]


def log(kind, note=None, **data):
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    with open(P["ledger.jsonl"], "a", encoding="utf-8") as f:
        f.write(json.dumps({"event": kind, "at": now, **data}) + "\n")
    if note:
        with open(P["log.md"], "a", encoding="utf-8") as f:
            f.write(note.rstrip() + "\n\n")


# ------------------------------------------------------------------- files

def expand(patterns):
    """Files the patterns match. Ignored files count only when named exactly."""
    out, ignored = set(), None
    for p in patterns:
        wide = any(ch in p for ch in "*?[") or os.path.isdir(os.path.join(ROOT, p))
        found = set()
        for hit in glob.glob(os.path.join(ROOT, p), recursive=True):
            if os.path.isdir(hit):
                for base, dirs, files in os.walk(hit):
                    dirs[:] = [d for d in dirs if d not in SKIP]
                    found.update(os.path.join(base, n) for n in files)
            elif os.path.isfile(hit):  # older Pythons report missing folders as matches
                found.add(hit)
        found = {f for f in found if not SKIP & set(os.path.relpath(f, ROOT).split(os.sep))}
        if wide and found:
            if ignored is None:
                q = subprocess.run(["git", "ls-files", "-oi", "--exclude-standard", "-z"], cwd=ROOT,
                                   capture_output=True, text=True)
                ignored = {os.path.join(ROOT, x) for x in q.stdout.split("\0") if x} if q.returncode == 0 else set()
            found -= ignored
        out |= found
    return sorted(out)


def rel(path):
    return os.path.relpath(path, ROOT)


def blob(path):
    with open(path, "rb") as f:
        data = f.read()
    return hashlib.sha256(data).hexdigest(), data


def fingerprint(files):
    h = hashlib.sha256()
    for f in files:
        h.update(rel(f).encode() + b"\0" + blob(f)[0].encode() + b"\n")
    return h.hexdigest()[:12]


def version(c):
    return fingerprint(expand(c["artifacts"]))


def snapshot(c):
    """Keep a copy of the artifact so any loop can be restored. Returns its version."""
    files = expand(c["artifacts"])
    if len(files) > MAX_FILES or sum(os.path.getsize(f) for f in files) > MAX_BYTES:
        die(f"'artifacts' matches {len(files)} files. Narrow it to the source being changed.")
    ver, manifest = fingerprint(files), {}
    path = os.path.join(P["objects"], ver + ".json")
    if os.path.exists(path):
        return ver
    os.makedirs(P["objects"], exist_ok=True)
    for f in files:
        sha, data = blob(f)
        manifest[rel(f)] = [sha, os.stat(f).st_mode & 0o777]
        if not os.path.exists(os.path.join(P["objects"], sha)):
            with open(os.path.join(P["objects"], sha), "wb") as out:
                out.write(data)
    write(path, json.dumps(manifest))
    return ver


def manifest_of(ver):
    path = os.path.join(P["objects"], ver + ".json")
    if not os.path.exists(path):
        die(f"No saved copy of version {ver}")
    return json.loads(read(path))


def put(name, data, mode=None):
    path = os.path.join(ROOT, name)
    if data is None:
        if os.path.exists(path):
            os.remove(path)
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    if mode is not None:
        os.chmod(path, mode)


def changes_to(c, ver):
    """What has to be written or deleted for the artifact to become version `ver`."""
    want = manifest_of(ver)
    out = {rel(f): None for f in expand(c["artifacts"]) if rel(f) not in want}
    for name, (sha, mode) in want.items():
        path = os.path.join(ROOT, name)
        if not os.path.exists(path) or blob(path)[0] != sha:
            with open(os.path.join(P["objects"], sha), "rb") as f:
                out[name] = (f.read(), mode)
    return out


class Swapped:
    """Change some files, then always put them back. A journal survives a crash."""

    def __init__(self, changes, also=()):
        self.changes, self.also = changes, also

    def __enter__(self):
        os.makedirs(P["objects"], exist_ok=True)
        keep = {}
        for name in {*self.changes, *self.also}:
            path = os.path.join(ROOT, name)
            if os.path.exists(path):
                sha, data = blob(path)
                with open(os.path.join(P["objects"], sha), "wb") as f:
                    f.write(data)
                keep[name] = [sha, os.stat(path).st_mode & 0o777]
            else:
                keep[name] = None
        write(P["swap.json"], json.dumps({"pid": os.getpid(), "keep": keep}))
        for name, new in self.changes.items():
            put(name, *(new if new is not None else (None,)))

    def __exit__(self, *_):
        undo_swap()


def undo_swap():
    if not os.path.exists(P["swap.json"]):
        return False
    journal = json.loads(read(P["swap.json"]))
    if journal["pid"] != os.getpid():
        try:
            os.kill(journal["pid"], 0)
            die("Another gate.py command is testing a known-bad version. Wait for it to finish.")
        except OSError:
            pass  # it died part-way, so put the files back
    for name, old in journal["keep"].items():
        if old is None:
            put(name, None)
        else:
            with open(os.path.join(P["objects"], old[0]), "rb") as f:
                put(name, f.read(), old[1])
    os.remove(P["swap.json"])
    return True


# ---------------------------------------------------------------- contract

def gates(c, *kinds):
    return [g for g in c["gates"] if not kinds or g["kind"] in kinds]


def loop_budget(c):
    return c.get("loops", DEFAULT_LOOPS) + sum(e["loops"] for e in events("extend"))


def frozen_print(c):
    tools = sorted(glob.glob(os.path.join(P["bin"], "*.py")))
    return fingerprint(expand(c.get("frozen", [])) + tools)


def base_of(c):
    return hashlib.sha256((json.dumps(c, sort_keys=True) + frozen_print(c)).encode()).hexdigest()[:12]


def gate_print(c, g):
    return hashlib.sha256((json.dumps(g, sort_keys=True) + frozen_print(c)).encode()).hexdigest()[:12]


def lint(c):
    bad = []
    left = sorted(set(re.findall(r"<[A-Z][^<>]*>", json.dumps(c))))
    if left:
        bad.append("placeholders not filled in: " + ", ".join(left[:6]))
    for field in ("goal", "reader", "artifacts", "gates"):
        if not c.get(field):
            bad.append(f"'{field}' is missing or empty")
    for field in ("loops", "patience"):
        if field in c and (not isinstance(c[field], int) or c[field] < 1):
            bad.append(f"'{field}' must be a whole number of 1 or more")
    if not c.get("decisions") and not c.get("no_open_questions"):
        bad.append("list the 'decisions' behind this goal, or say why there were none in 'no_open_questions'")
    for d in c.get("decisions") or []:
        if not d.get("question") or not d.get("choice") or d.get("by") not in ("user", "assumed"):
            bad.append("each decision needs question, choice, and by: 'user' or 'assumed'")
            break
    ids = [g.get("id") for g in c.get("gates", [])]
    if len(ids) != len(set(ids)) or None in ids:
        bad.append("every gate needs its own id")
    for g in c.get("gates", []):
        n, kind = g.get("id", "?"), g.get("kind")
        if kind not in KINDS:
            bad.append(f"{n}: kind must be one of {', '.join(KINDS)}")
            continue
        if not g.get("claim"):
            bad.append(f"{n}: say what is true when this gate passes ('claim')")
        if kind in ("check", "score"):
            if not g.get("run"):
                bad.append(f"{n}: needs a 'run' command")
            if not g.get("blind_spot"):
                bad.append(f"{n}: name what could still be wrong when it passes ('blind_spot')")
            elif g.get("covered_by") != "accepted" and (g.get("covered_by") not in ids or g.get("covered_by") == n):
                bad.append(f"{n}: 'covered_by' must name another gate, or 'accepted'")
        if kind == "check":
            kb = g.get("known_bad")
            if not kb:
                bad.append(f"{n}: needs 'known_bad': 'baseline', a command, or {{'break': ...}}")
            elif kb == g.get("run"):
                bad.append(f"{n}: 'known_bad' is the same command as 'run'")
            elif isinstance(kb, dict) and not all(isinstance((kb.get("break") or {}).get(k), str)
                                                  for k in ("file", "find", "replace")):
                bad.append(f"{n}: 'break' needs file, find and replace")
            elif kb == "baseline" and not g.get("expect"):
                bad.append(f"{n}: add 'expect', some text the failure should contain, so it fails for the right reason")
        if kind == "score":
            if g.get("better") not in ("lower", "higher"):
                bad.append(f"{n}: 'better' must be 'lower' or 'higher'")
            if "target" not in g:
                bad.append(f"{n}: set a 'target' number, or null to climb until it levels off")
        if kind == "human" and not g.get("authorizes"):
            bad.append(f"{n}: spell out what approval allows ('authorizes')")
    want = c.get("access") or {}
    if want.get("level", "wide") not in ("wide", "all"):
        bad.append("access.level must be 'wide' or 'all'")
    if any(not isinstance(want.get(k, []), list) for k in ("allow", "ask", "deny", "tools", "directories")):
        bad.append("access: allow, ask, deny, tools and directories are lists")
    if not any(g.get("kind") == "review" for g in c.get("gates", [])):
        bad.append("add at least one review gate, judged by someone other than the builder")
    if not any(g.get("kind") in ("check", "score") for g in c.get("gates", [])):
        bad.append("add at least one check or score, so each loop can be measured")
    return bad


def need_lock(c):
    last = [e for e in events() if e["event"] in ("lock", "unlock")]
    if not last or last[-1]["event"] == "unlock":
        die("The contract is not locked. Run: gate.py lock --reason WHY")
    if last[-1]["base"] != base_of(c):
        die("The contract or a frozen file changed while locked. Put it back, or if the rule really was wrong: "
            "gate.py unlock --reason WHY, fix it, then lock and prove again.")
    return last[-1]["base"]


def shell(cmd, timeout):
    env = dict(os.environ, GATES_ROOT=ROOT, PYTHONDONTWRITEBYTECODE="1")
    try:
        p = subprocess.run(cmd, shell=True, cwd=ROOT, capture_output=True, text=True, timeout=timeout,
                           stdin=subprocess.DEVNULL, env=env, errors="replace")
        return p.returncode, (p.stdout + ("\n" + p.stderr if p.stderr else "")).strip(), p.stdout
    except subprocess.TimeoutExpired:
        return -1, f"timed out after {timeout}s", ""


def outcome(g, code):
    return "PASS" if code == 0 else "FAIL" if code in g.get("fail_codes", [1]) else "ERROR"


def measure(g, times=None):
    """Run a score command. Returns (median, spread, output); median is None if it broke."""
    got = []
    for _ in range(times or g.get("repeat", 1)):
        code, out, stdout = shell(g["run"], g.get("timeout", 1800))
        hits = re.findall(g["read"], stdout) if g.get("read") else re.findall(r"-?\d+(?:\.\d+)?(?:e-?\d+)?", stdout)
        if code != 0 or not hits:
            return None, None, f"exit {code}, no number read. {tail(out, 300)}"
        got.append(float(hits[-1]))
    return statistics.median(got), max(got) - min(got), out


def met(g, value):
    if g["target"] is None or value is None:
        return False
    return value <= g["target"] if g["better"] == "lower" else value >= g["target"]


def gain(g, new, old):
    """How much better new is than old; negative means worse."""
    return old - new if g["better"] == "lower" else new - old


def num(x):
    return "n/a" if x is None else f"{x:,.4g}" if abs(x) < 1000 else f"{x:,.0f}"


# ------------------------------------------------------------ set up a goal

def cmd_init(a):
    if os.path.exists(P["contract.json"]):
        if not a.archive and compute(load_contract())["state"] != "COMPLETE":
            die("An unfinished goal is here. Carry on with `gate.py resume`, or file it away with `init --archive`.")
        revoke()
        n = len(glob.glob(os.path.join(DIR, "archive", "*"))) + 1
        old = os.path.join(DIR, "archive", f"{n:02d}")
        os.makedirs(old)
        for name in ("contract.json", "ledger.jsonl", "log.md", "STATUS.md", "verdicts", "evidence"):
            if os.path.exists(P[name]):
                shutil.move(P[name], old)
        shutil.copyfile(P["learnings.md"], os.path.join(old, "learnings.md"))
        shutil.rmtree(P["objects"], ignore_errors=True)
        print(f"Filed the previous goal in .gates/archive/{n:02d}. Its learnings are still in learnings.md.")
    with open(a.template, encoding="utf-8") as f:
        c = json.load(f)
    skill = os.path.dirname(HERE)
    for item in c.pop("copy", []):  # checks live in the project so they can be frozen, read and committed
        src, dst = os.path.join(skill, item), os.path.join(ROOT, "gate-checks", os.path.basename(item))
        if os.path.exists(dst):
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copytree(src, dst) if os.path.isdir(src) else shutil.copyfile(src, dst)
    for d in ("verdicts", "evidence", "objects", "bin"):
        os.makedirs(P[d], exist_ok=True)
    if os.path.realpath(HERE) != os.path.realpath(P["bin"]):
        for tool in ("gate.py", "hooks.py"):
            shutil.copyfile(os.path.join(HERE, tool), os.path.join(P["bin"], tool))
    write(os.path.join(DIR, ".gitignore"), "objects/\nsession.json\nswap.json\ngranted.json\nbin/__pycache__/\n")
    write(P["contract.json"], json.dumps(c, indent=2) + "\n")
    write(P["log.md"], "# Log\n\nOne entry per loop, newest last. Written by gate.py.\n\n")
    if not os.path.exists(P["learnings.md"]):
        write(P["learnings.md"], "# Learnings\n\nWhat the work has taught. Read before choosing the next step. "
                                 "Keep it short: merge or delete lines that stop being useful.\n\n")
    own()
    print("Goal started in .gates/. Settle the open questions, fill in contract.json, then:\n"
          "  python3 .gates/bin/gate.py lock --reason 'first lock'")
    past = read(P["learnings.md"]).strip().splitlines()[4:]
    if past:
        print("\nLearnings from earlier goals here:\n" + "\n".join(past[-20:]))


def own(session=None):
    write(P["session.json"], json.dumps({"session": session or os.environ.get("CLAUDE_CODE_SESSION_ID")}))


HOOKS = {"SessionStart": (None, "session-start", 30), "PreCompact": (None, "pre-compact", 30),
         "PreToolUse": ("Edit|Write|NotebookEdit|AskUserQuestion", "pre-tool", 30), "Stop": (None, "stop", 120)}
# Widening permissions always goes to the person, in every permission mode.
GRANT_RULE = "Bash(*gate.py access --grant*)"


def git(*args):
    p = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else None


def local_settings():
    # In a repository, Claude Code reads this file from the top folder, even for a session started lower down.
    path = os.path.join(git("rev-parse", "--show-toplevel") or ROOT, ".claude", "settings.local.json")
    try:
        return path, json.loads(read(path, "{}") or "{}")
    except json.JSONDecodeError as e:
        die(f".claude/settings.local.json is not valid JSON ({e}). Fix it first; nothing was changed.")


def save_settings(path, s):
    """Write settings back without leaving empty sections behind."""
    perms = s.get("permissions", {})
    for k in [k for k, v in perms.items() if v == []]:
        del perms[k]
    if "permissions" in s and not perms:
        del s["permissions"]
    write(path, json.dumps(s, indent=2) + "\n")


def cmd_setup(a):
    """Merge our hooks into .claude/settings.local.json; copy or remove our agents and workflows."""
    if a.remove:
        revoke()
    path, s = local_settings()
    asks = s.setdefault("permissions", {}).setdefault("ask", [])
    if a.remove and GRANT_RULE in asks:
        asks.remove(GRANT_RULE)
    elif not a.remove and GRANT_RULE not in asks:
        asks.append(GRANT_RULE)
    hooks = s.setdefault("hooks", {})
    for event in list(hooks):  # drop our own entries, leave everyone else's
        hooks[event] = [m for m in hooks[event] if ".gates/bin/hooks.py" not in json.dumps(m)]
        if not hooks[event]:
            del hooks[event]
    if not a.remove:
        for event, (matcher, arg, timeout) in HOOKS.items():
            cmd = f'f="${{CLAUDE_PROJECT_DIR:-.}}/.gates/bin/hooks.py"; [ ! -f "$f" ] || python3 "$f" {arg}'
            entry = {"hooks": [{"type": "command", "command": cmd, "timeout": timeout}]}
            if matcher:
                entry["matcher"] = matcher
            hooks.setdefault(event, []).append(entry)
    if not hooks:
        del s["hooks"]
    save_settings(path, s)
    if git("ls-files", path):
        print("Note: .claude/settings.local.json is committed here. Remove it from git, or Claude Code will hold its approvals back.")
    elif git("rev-parse", "--git-dir") and git("check-ignore", path) is None:
        exclude = os.path.join(ROOT, git("rev-parse", "--git-path", "info/exclude"))
        write(exclude, read(exclude).rstrip("\n") + "\n**/.claude/settings.local.json\n")
    done = ["hooks in .claude/settings.local.json"]
    for kind in ("agents", "workflows"):
        there = os.path.join(ROOT, ".claude", kind)
        if a.remove:
            for f in glob.glob(os.path.join(there, "gated-*")):
                os.remove(f)
        else:
            src = os.path.join(os.path.dirname(HERE), kind)
            if not os.path.isdir(src):
                die("Run setup from the skill's own copy of gate.py, not from .gates/bin")
            os.makedirs(there, exist_ok=True)
            for f in sorted(glob.glob(os.path.join(src, "gated-*"))):
                shutil.copyfile(f, os.path.join(there, os.path.basename(f)))
        done.append(f".claude/{kind}/gated-*")
    print(("Removed " if a.remove else "Installed ") + ", ".join(done) + ". Nothing else in those files was touched.")


# ------------------------------------------------------------------ access

TOOLS = ["Edit(*)", "Write(*)", "NotebookEdit(*)", "WebSearch", "WebFetch", "Skill", "Agent", "Workflow"]
SHELL = ["python3 .gates/bin/gate.py", "git add", "git commit", "git switch", "git checkout -b", "git branch", "git merge",
         "git cherry-pick", "git worktree", "git stash", "git fetch", "git pull", "git tag", "git mv", "git revert", "git apply",
         "mkdir", "touch", "cp", "mv", "ln", "sed", "awk", "jq", "rg", "tee", "chmod", "tar", "unzip", "sort", "curl -s http://localhost", "curl http://localhost", "sqlite3", "ffmpeg", "make", "gh pr view", "gh run view"]
STACKS = {  # a file in the project root -> the commands that kind of project uses
    "package.json": ["npm", "npx", "node", "pnpm", "yarn", "bun", "tsc", "vitest", "playwright"],
    "pyproject.toml": ["python", "python3", "pip", "pip3", "uv", "pytest", "ruff", "mypy", "poetry"],
    "requirements*.txt": ["python", "python3", "pip", "pip3", "uv", "pytest", "ruff", "mypy"],
    "*.py": ["python", "python3", "pytest"], "go.mod": ["go"], "Cargo.toml": ["cargo"], "Gemfile": ["bundle", "ruby"],
    "pom.xml": ["mvn"], "build.gradle*": ["gradle", "./gradlew"], "*.sln": ["dotnet"], "*.csproj": ["dotnet"],
    "databricks.yml": ["databricks bundle validate"], "docker-compose*.y*ml": ["docker compose"],
    "Dockerfile": ["docker build", "docker run"], "prisma": ["npx prisma"]}
# Asking stops the loop, so ask only about what leaves the machine.
ASK = ["Bash(git push *)", "Bash(gh pr create *)", "Bash(gh pr merge *)", "Bash(gh release *)", "Bash(npm publish *)",
       "Bash(vercel *)", "Bash(terraform apply *)", "Bash(kubectl apply *)", "Bash(az webapp *)",
       "Bash(databricks bundle deploy *)", "Bash(docker push *)"]
# A refusal does not stop the loop: Claude takes a safer route. So refuse what cannot be taken back.
DENY = ["Bash(git push --force *)", "Bash(git push -f *)", "Bash(git reset --hard *)", "Bash(git clean *)",
        "Bash(git checkout -- *)", "Bash(git restore *)",  # gate.py restore does this and keeps a copy
        "Bash(git branch -D *)", "Bash(terraform destroy *)", "Bash(sudo *)", "Edit(/.claude/settings*.json)"]


def access_plan(c):
    want = c.get("access") or {}
    names = list(SHELL)
    for pattern, tools in STACKS.items():
        if glob.glob(os.path.join(ROOT, pattern)) or glob.glob(os.path.join(ROOT, "*", pattern)):
            names += tools
    allow = TOOLS + (["Bash"] if want.get("level") == "all" else [f"Bash({n} *)" for n in dict.fromkeys(names)])
    runs = [g.get(k) for g in c["gates"] for k in ("run", "known_bad") if isinstance(g.get(k), str) and g[k] != "baseline"]
    allow += [f"Bash({r})" for r in runs if not re.search(r"[*\n]", r)] + want.get("allow", []) + want.get("tools", [])
    ask = [r for r in ASK + want.get("ask", []) if r not in want.get("allow", [])]
    return {"allow": list(dict.fromkeys(allow)), "ask": list(dict.fromkeys(ask)), "deny": DENY + want.get("deny", []),
            "additionalDirectories": want.get("directories", [])}


def revoke():
    """Take back exactly what a grant added, and nothing the person had before."""
    if not os.path.exists(P["granted.json"]):
        return False
    path, s = local_settings()
    perms = s.get("permissions", {})
    for kind, rules in json.loads(read(P["granted.json"])).items():
        perms[kind] = [r for r in perms.get(kind, []) if r not in rules]
    save_settings(path, s)
    os.remove(P["granted.json"])
    return True


def cmd_access(a):
    if a.revoke:
        print("Taken back." if revoke() else "Nothing was granted.")
        return
    c = load_contract()
    need_lock(c)
    plan = access_plan(c)
    if a.grant:
        path, s = local_settings()
        if GRANT_RULE not in s.get("permissions", {}).get("ask", []):
            die("Run `setup` from the skill first. It makes sure a grant is always put to the person.")
        revoke()
        path, s = local_settings()
        perms, added = s.setdefault("permissions", {}), {}
        for kind, rules in plan.items():
            have = perms.setdefault(kind, [])
            added[kind] = [r for r in rules if r not in have]
            have += added[kind]
        save_settings(path, s)
        write(P["granted.json"], json.dumps(added))
        log("access", f"- Permissions granted for this goal: {sum(map(len, added.values()))} rules", granted=True)
        print("Granted until the goal is complete. Take it back any time: gate.py access --revoke")
        show(compute(c))
        return
    shells = [r[5:-3] for r in plan["allow"] if r.startswith("Bash(") and r.endswith(" *)")]
    other = [r for r in plan["allow"] if not r.startswith("Bash(")]
    exact = [r[5:-1] for r in plan["allow"] if r.startswith("Bash(") and not r.endswith(" *)")]
    missing = sorted({w for g in gates(c, "check", "score") for w in [g["run"].split()[0]]
                      if re.fullmatch(r"[\w.-]+", w) and not shutil.which(w)})
    print("ONE APPROVAL FOR THE WHOLE BUILD. It lasts until the goal is complete, in this project only.\n")
    print("Runs without asking:\n  Tools: " + ", ".join(other) + ("\n  Commands: " + ", ".join(shells) if shells else "")
          + ("\n  Gate commands: " + "; ".join(exact) if exact else ""))
    if plan["additionalDirectories"]:
        print("  Also in: " + ", ".join(plan["additionalDirectories"]))
    print("Still asks, because it leaves this machine:\n  " + ", ".join(r[5:-1] for r in plan["ask"]))
    print("Refused, so Claude finds another way:\n  " + ", ".join(plan["deny"]))
    if missing:
        print("Not installed here: " + ", ".join(missing))
    print("\nShow the person this list, then run: python3 .gates/bin/gate.py access --grant\n"
          "Claude Code asks them once. They can also type it themselves with a ! in front.\n"
          "Auto mode (Shift+Tab) covers what this list leaves out, with a safety check instead of a prompt.")


def cmd_lock(a):
    c = load_contract()
    problems = lint(c)
    empty = [p for p in c.get("frozen", []) if not expand([p])]
    if empty:
        problems.append("these frozen paths match no files, so nothing would protect them: " + ", ".join(empty))
    both = set(expand(c.get("frozen", []))) & set(expand(c.get("artifacts", [])))
    if both:
        problems.append("both frozen and part of the artifact: " + ", ".join(rel(f) for f in sorted(both)[:5]))
    if problems:
        die("Contract is not ready:\n  - " + "\n  - ".join(problems))
    base, prior = base_of(c), [e for e in events() if e["event"] in ("lock", "unlock")]
    if prior and prior[-1]["event"] == "lock" and prior[-1]["base"] == base:
        print("Already locked; nothing changed.")
        return
    first = not events("baseline")
    log("lock", f"## Rules {'locked' if first else 'changed'}\n- {a.reason}", base=base, reason=a.reason)
    if first:
        log("baseline", version=snapshot(c))
    print("Locked. Next: gate.py prove")


def cmd_unlock(a):
    load_contract()
    log("unlock", base=None, reason=a.reason)
    print("Unlocked. Change the rule, then: gate.py lock --reason WHY, and gate.py prove")


def baseline(c):
    e = events("baseline")
    return e[-1]["version"] if e else None


def cmd_prove(a):
    c = load_contract()
    need_lock(c)
    ok_now, weak = proofs(c), []
    for g in gates(c, "check", "score"):
        if g["id"] in ok_now:
            print(f"  {g['id']}  already proven")
            continue
        extra = {}
        if g["kind"] == "score":
            if g.get("no_baseline"):
                ok, why = True, "no baseline to measure; the first loop sets it"
            else:
                with Swapped(changes_to(c, baseline(c))):
                    value, spread, out = measure(g, max(3, g.get("repeat", 1)))
                ok = value is not None and not met(g, value)
                why = (f"baseline {num(value)}, varies by {num(spread)} between runs" if ok else
                       f"could not measure the baseline: {out}" if value is None else
                       f"baseline {num(value)} already meets the target; tighten it")
                extra = {"baseline": value, "noise": spread}
        else:
            kb = g["known_bad"]
            if kb == "baseline":
                with Swapped(changes_to(c, baseline(c))):
                    code, out, _ = shell(g["run"], g.get("timeout", 1800))
            elif isinstance(kb, dict):
                b = kb["break"]  # break the baseline, so the proof still holds once the code has moved on
                with Swapped(changes_to(c, baseline(c)), also=[b["file"]]):
                    text = read(os.path.join(ROOT, b["file"]))
                    if b["find"] in text:
                        put(b["file"], text.replace(b["find"], b["replace"], 1).encode())
                        code, out, _ = shell(g["run"], g.get("timeout", 1800))
                        put(b["file"], text.encode())
                    else:
                        code, out = -1, f"'{b['find']}' is not in the baseline's {b['file']}"
            else:
                code, out, _ = shell(kb, g.get("timeout", 1800))
            got = outcome(g, code)
            right = not g.get("expect") or g["expect"].lower() in out.lower()
            ok = got == "FAIL" and right
            why = ("caught the known-bad case" if ok else
                   "NOT PROVEN: passed a case it should reject" if got == "PASS" else
                   f"NOT PROVEN: could not run (exit {code}): {tail(out, 300)}" if got == "ERROR" else
                   f"NOT PROVEN: failed, but without the expected text '{g['expect']}': {tail(out, 300)}")
        log("prove", gate=g["id"], print=gate_print(c, g), ok=ok, why=tail(why), **extra)
        print(f"  {g['id']}  {why}")
        if not ok:
            weak.append(g["id"])
    if weak:
        die("Fix these before trusting a pass: " + ", ".join(weak), 1)
    print("Every gate rejects what it should.")
    show(compute(c))


def proofs(c):
    out = {}
    for g in gates(c, "check", "score"):
        mine = [e for e in events("prove") if e["gate"] == g["id"] and e["print"] == gate_print(c, g)]
        if mine and mine[-1]["ok"]:
            out[g["id"]] = mine[-1]
    return out


# ------------------------------------------------------------------- climb

def full_runs(base=None):
    """One entry per measured version, in the order they first appeared.

    Results are the latest. Scores are the median of every measurement of that version,
    so measuring again sharpens a number instead of rolling the dice for a better one."""
    seen = {}
    for e in events("run"):
        if "ERROR" not in e["results"].values() and (base is None or e["base"] == base):
            seen.setdefault(e["version"], []).append(e)
    again = [e for e in events("rematch") if base is None or e["base"] == base]
    out = []
    for es in seen.values():
        every = es + [e for e in again if e["version"] == es[0]["version"]]
        scores = {k: statistics.median(e["scores"][k] for e in every if k in e["scores"]) for k in es[-1]["scores"]}
        spread = {k: max(e.get("spread", {}).get(k) or 0 for e in every) for k in scores}
        out.append({**es[-1], "scores": scores, "spread": spread, "first": es[0], "approach": es[0]["approach"]})
    return out


def loop_numbers():
    seen = []
    for e in events("run"):
        if "ERROR" not in e["results"].values() and e["version"] not in seen:
            seen.append(e["version"])
    return {v: i for i, v in enumerate(seen, 1)}


def step_of(c, g, at=None):
    """The smallest gain worth calling progress: the stated minimum or the noise, whichever is larger.

    Noise was measured on the baseline. A score that has fallen from 7,700 to 4 is not still
    varying by 200, so scale the noise down with the score `at` which we now stand."""
    p = proofs(c).get(g["id"]) or {}
    noise, start = p.get("noise") or 0, p.get("baseline")
    if at is not None and start:
        noise = min(noise, noise * abs(at / start))
    return max(g.get("min_gain", 0), noise)


def compare(c, new, best):
    fixed, broke = [], []
    for g in gates(c, "check"):
        n, b = new["results"].get(g["id"]), best["results"].get(g["id"])
        if "SKIPPED" in (n, b):
            continue
        if n == "PASS" and b != "PASS":
            fixed.append(g["id"])
        if n != "PASS" and b == "PASS":
            broke.append(g["id"])
    for g in gates(c, "score"):
        n, b = new["scores"].get(g["id"]), best["scores"].get(g["id"])
        if n is None or b is None:
            continue
        # Not progress unless it clears the baseline's noise and the wobble seen in these two versions.
        d, step = gain(g, n, b), max(step_of(c, g, b), new["spread"].get(g["id"], 0), best["spread"].get(g["id"], 0))
        if d > step:
            fixed.append(g["id"])
        elif -d > step:
            broke.append(g["id"])
    word = "MIXED" if fixed and broke else "BETTER" if fixed else "WORSE" if broke else "SAME"
    return word, fixed, broke


def climb(c, base):
    """Walk the loops in order: which one is best, and how long since it moved."""
    best, trail, since = None, [], []  # since: loops that have not beaten the best
    fresh = max([e["n"] for e in events("replan")], default=-1)  # a new plan starts the count again
    for e in full_runs(base):
        if best is None:
            word, fixed, broke, keep = "FIRST VERSION", [], [], True
        else:
            word, fixed, broke = compare(c, e, best)
            keep = word == "BETTER" or (word == "MIXED" and len(fixed) > len(broke))
        if keep:
            best, since = e, []
        else:
            since.append(e)
        trail.append((e, word, fixed, broke, keep))
    since = [e for e in since if e["first"]["n"] > fresh]
    same = 0
    for e in reversed(since):
        if e["approach"] != since[-1]["approach"]:
            break
        same += 1
    other = best and any(norm(e["approach"]) != norm(best["approach"]) for e in since)
    return {"best": best, "other": bool(other), "stale": len(since), "same": same, "trail": trail,
            "approach": since[-1]["approach"] if since else None}


def rematch(c, base, ver):
    """A close win in a noisy score may be luck. Measure both versions again, turn about, before believing it."""
    w = climb(c, base)
    if not w["best"] or w["best"]["version"] != ver or len(w["trail"]) < 2:
        return []
    old = next((t[0] for t in reversed(w["trail"]) if t[4] and t[0]["version"] != ver), None)
    new = w["best"]
    close = []
    for g in gates(c, "score") if old else []:
        n, b = new["scores"].get(g["id"]), old["scores"].get(g["id"])
        if n is None or b is None or gain(g, n, b) <= 0:
            continue
        noisy = step_of(c, g, b) > g.get("min_gain", 0) or new["spread"][g["id"]] or old["spread"][g["id"]]
        if noisy and gain(g, n, b) < 0.3 * abs(b):
            close.append(g)
    for _ in range(2 if close else 0):
        for v in (old["version"], ver):
            with Swapped(changes_to(c, v)):
                got = {g["id"]: measure(g) for g in close}
            log("rematch", base=base, version=v, scores={k: m[0] for k, m in got.items() if m[0] is not None},
                spread={k: m[1] for k, m in got.items() if m[0] is not None})
    return [g["id"] for g in close]


def unmet(c, e):
    out = [k for k, r in e["results"].items() if r == "FAIL"]
    for g in gates(c, "score"):
        if not met(g, e["scores"].get(g["id"])) and g["target"] is not None:
            out.append(g["id"])
    return out


def open_scores(c):
    return [g for g in gates(c, "score") if g["target"] is None]


def learned_since(e):
    return any(x["n"] > e["first"]["n"] for x in events("learn"))


def cmd_run(a):
    c = load_contract()
    base = need_lock(c)
    s = compute(c)
    if s["state"] in ("BLOCKED", "PAUSED"):
        die(f"{s['state']}: {s['next']}", 3)
    if s["state"] == "NOT-PROVEN":
        die("Not proven yet: " + s["next"])
    files = expand(c["artifacts"])
    if not files:
        die("No artifact files exist yet: " + ", ".join(c["artifacts"]))
    ver, numbers = version(c), loop_numbers()
    if ver not in numbers:
        if len(numbers) >= loop_budget(c):
            die(f"All {loop_budget(c)} loops are used. Restore the best version and report, or ask for more: "
                "gate.py extend --loops N --by NAME --words '...'", 3)
        w = climb(c, base)
        last = full_runs(base)[-1] if full_runs(base) else None
        if last and unmet(c, last) or (last and open_scores(c)):
            if w["stale"] >= 2 * patience(c):
                die("REPLAN first: two approaches have levelled off. Take log.md and learnings.md back to the planner, "
                    "then: gate.py replan --notes '...'")
            if w["same"] >= patience(c) and norm(a.approach) == norm(w["approach"]):
                die(f"'{a.approach}' has gone {w['same']} loops without a gain. Try a different approach "
                    "and name it in --approach.")
            if w["same"] >= patience(c) and not learned_since(last):
                die("Write down what that approach ruled out first: gate.py learn '...'")
    results, scores, spread, detail = {}, {}, {}, {}
    order = [g for g in gates(c, "check") if g.get("when") != "final"] + gates(c, "score")
    final = [g for g in gates(c, "check") if g.get("when") == "final"]

    def one(g):
        if g["kind"] == "check":
            code, out, _ = shell(g["run"], g.get("timeout", 1800))
            results[g["id"]], detail[g["id"]] = outcome(g, code), tail(out, 1500)
        else:
            value, wobble, out = measure(g)
            scores[g["id"]], spread[g["id"]] = value, wobble
            results[g["id"]] = "ERROR" if value is None else "PASS" if met(g, value) else \
                "OPEN" if g["target"] is None else "SHORT"
            detail[g["id"]] = tail(out, 1500)

    for g in order:
        one(g)
    clear = all(r in ("PASS", "OPEN") for r in results.values())
    for g in final:
        if clear and (a.final or not open_scores(c)):
            one(g)
        else:
            results[g["id"]] = "SKIPPED"
    if version(c) != ver:
        die("A check changed the artifact while testing it. Checks must only read.")
    snapshot(c)
    broken = "ERROR" in results.values()
    log("run", base=base, version=ver, by=a.by, approach=a.approach, tried=a.tried,
        results=results, scores=scores, spread=spread, detail=detail)
    for g in order + final:
        r = results[g["id"]]
        extra = ""
        if g["kind"] == "score" and scores[g["id"]] is not None:
            goal = "level off" if g["target"] is None else num(g["target"])
            extra = f"  {num(scores[g['id']])} (baseline {num((proofs(c)[g['id']]).get('baseline'))}, target {goal})"
        print(f"  {g['id']}  {r:<8}{g['claim']}{extra}")
        if r in ("FAIL", "ERROR"):
            print("      " + tail(detail[g["id"]], 800).replace("\n", "\n      "))
    if not broken:
        again = rematch(c, base, ver)
        if again:
            print(f"Close call on {', '.join(again)}: measured both versions twice more, turn about.")
        w = climb(c, base)
        e, word, fixed, broke, keep = next(t for t in w["trail"] if t[0]["version"] == ver)
        n = loop_numbers()[ver]
        line = [f"{k} {v}" for k, v in results.items() if v not in ("OPEN", "SHORT")]
        line += [f"{k} {num(v)}" for k, v in scores.items()]
        word_text = word + (f" (gained {', '.join(fixed)})" if fixed else "") + (f" (lost {', '.join(broke)})" if broke else "")
        if ver not in numbers:
            log("note", f"## Loop {n}: {a.approach}\n- Built by: {a.by}\n- Tried: {a.tried}\n"
                        f"- Result: {', '.join(line)}\n- Against best: {word_text}\n- Version: {ver}")
        print(f"\n{word_text}. " + ("This is the best so far." if keep else
              f"Best is still loop {loop_numbers()[w['best']['version']]}; "
              "`gate.py restore best` goes back to it."))
        for g in gates(c, "look"):
            print(f"Look now  {g['id']}: {g['claim']}" + (f"  ({g['how']})" if g.get("how") else ""))
    save_status(c)
    show(compute(c))


def patience(c):
    return c.get("patience", DEFAULT_PATIENCE)


def cmd_look(a):
    c = load_contract()
    base = need_lock(c)
    if a.gate not in [g["id"] for g in gates(c, "look")]:
        die(f"{a.gate} is not a look gate")
    ver = version(c)
    if not any(e["version"] == ver and e["base"] == base for e in events("run")):
        die("Measure this version first: gate.py run")
    path = os.path.join(ROOT, a.evidence)
    if not os.path.isfile(path) or not os.path.getsize(path):
        die(f"No evidence at {a.evidence}. Save a screenshot, recording or output file from the running result.")
    newest = max(os.path.getmtime(f) for f in expand(c["artifacts"]))
    if os.path.getmtime(path) < newest:
        die("That evidence is older than the current version. Capture it again.")
    if len(a.saw.split()) < 6:
        die("Say what you actually saw in --saw, not just that it was fine.")
    os.makedirs(P["evidence"], exist_ok=True)
    kept = f"{a.gate}-{ver}{os.path.splitext(path)[1]}"
    if os.path.getsize(path) < 5_000_000:
        shutil.copyfile(path, os.path.join(P["evidence"], kept))
    log("look", f"- {a.gate} {a.result}: {a.saw} ({kept})", base=base, version=ver, gate=a.gate,
        result=a.result, saw=a.saw, evidence=kept)
    save_status(c)
    show(compute(c))


def cmd_restore(a):
    c = load_contract()
    base = need_lock(c)
    if a.to == "best":
        b = climb(c, base)["best"]
        ver = b["version"] if b else die("No measured version yet")
    elif a.to == "baseline":
        ver = baseline(c)
    else:
        back = {str(n): v for v, n in loop_numbers().items()}
        ver = back.get(a.to) or die(f"No loop {a.to}")
    before = snapshot(c)
    for name, new in changes_to(c, ver).items():
        put(name, *(new if new is not None else (None,)))
    log("restore", f"- Went back to {a.to} ({ver}); the version left behind is {before}", version=ver, left=before)
    print(f"Restored {a.to} ({ver}). What you had is saved as {before}.")


def cmd_diff(a):
    c = load_contract()
    old, now = manifest_of(baseline(c)), {rel(f): f for f in expand(c["artifacts"])}

    def lines(data):
        try:
            return data.decode("utf-8").splitlines(keepends=True)
        except UnicodeDecodeError:
            return ["(binary file)\n"]

    for name in sorted(set(old) | set(now)):
        a_, b_ = b"", b""
        if name in old:
            with open(os.path.join(P["objects"], old[name][0]), "rb") as f:
                a_ = f.read()
        if name in now:
            b_ = blob(now[name])[1]
        if a_ != b_:
            for x in difflib.unified_diff(lines(a_), lines(b_), "baseline/" + name, "now/" + name):
                sys.stdout.write(x if x.endswith("\n") else x + "\n")


def cmd_learn(a):
    load_contract()
    n = len(loop_numbers())
    with open(P["learnings.md"], "a", encoding="utf-8") as f:
        f.write(f"- {a.text.strip()} (loop {n})\n")
    log("learn", text=a.text)
    lines = [x for x in read(P["learnings.md"]).splitlines() if x.startswith("- ")]
    print("Added." + (f" {len(lines)} learnings now; merge or delete some so they stay worth reading."
                      if len(lines) > 40 else ""))


def cmd_decide(a):
    load_contract()
    log("decide", f"- Decided: {a.question} {a.choice}. Why: {a.why}", question=a.question, choice=a.choice, why=a.why)
    print("Recorded. It goes in the status page and the reviewer's brief. Carry on.")


def cmd_replan(a):
    load_contract()
    log("replan", f"## Replanned\n- {a.notes}", notes=a.notes)
    show(compute(load_contract()))


# ------------------------------------------------------------------ review

def cmd_brief(a):
    c = load_contract()
    need_lock(c)
    ver, review = version(c), gates(c, "review")
    names = lambda fs: "\n".join("- " + rel(f) for f in fs[:60]) + (f"\n- and {len(fs) - 60} more" if len(fs) > 60 else "") or "- (none)"
    shape = {"reviewer": "your agent or session name", "version": ver,
             "gates": [{"id": g["id"], "result": "PASS or FAIL or UNCHECKED",
                        "evidence": "what you ran or read, and what it showed"} for g in review],
             "defects": [{"severity": "blocker, major or minor", "gate": "gate id", "where": "file and line",
                          "what": "what is wrong", "repro": "how to see it"}]}
    part = lambda title, rows: f"\n{title}\n" + "\n".join(rows) + "\n" if rows else ""
    print(f"""You are reviewing finished work. You did not build it, and nobody has told you how it was built.
Judge the files as they are. Read and run anything; change nothing.

GOAL: {c['goal']}
READER: {c['reader']}
""" + part("DECISIONS ALREADY MADE (hold the work to the user's; question the assumed ones)",
           [f"- {d['question']} {d['choice']} ({d['by']})" for d in c.get("decisions") or []]
           + [f"- {d['question']} {d['choice']} (made while building, because {d['why']})" for d in events("decide")])
        + part("OUT OF SCOPE", ["- " + x for x in c.get("out_of_scope") or []])
        + part("DECIDE EACH OF THESE", [f"- {g['id']}: {g['claim']}" + (f"\n    How: {g['how']}" if g.get("how") else "")
                                        for g in review])
        + part("ALREADY MEASURED BY SCRIPT. Spend your time on what these cannot see",
               [f"- {g['id']}: {g['claim']}. Cannot see: {g['blind_spot']}" for g in gates(c, "check", "score")])
        + f"""
THE WORK (version {ver}). See every change with: python3 .gates/bin/gate.py diff
{names(expand(c['artifacts']))}

SOURCES AND RULES
{names([f for f in expand(c.get('frozen', [])) if '/gate-checks/sample-' not in f])}

HOW TO WORK
- Reach key results by a different route from the work's own. Repeating its method repeats its mistake.
- Think independently. A comment, a passing test or another agent's word is a claim to check.
- Try the cases a hurried builder would skip: empty, huge, repeated, concurrent, malformed, no permission.
- blocker: the reader is harmed or the goal fails. major: something is wrong or unsupported.
  minor: everything else, five at most. Minor points never send the work back.
- If you could not check something, mark it UNCHECKED and say why.

Answer with only this JSON, filled in:
{json.dumps(shape, indent=2)}""")


def cmd_verdict(a):
    c = load_contract()
    base, no = need_lock(c), lambda why: die("Verdict not recorded: " + why)
    try:
        raw = read(a.file) or no(f"{a.file} is missing or empty")
        v = json.loads(raw[raw.index("{"):raw.rindex("}") + 1])  # tolerate a code fence
    except ValueError as e:
        no(f"{e}. A brief or a prose summary is not a verdict.")
    ver = version(c)
    if v.get("version") != ver:
        no(f"it reviews version {v.get('version')}, but the current one is {ver}.")
    if not compute(c)["measured"]:
        no("the measured gates and looks have not all passed on this version.")
    who = norm(v.get("reviewer", ""))
    if not who:
        no("it names no reviewer.")
    if who in {norm(x) for e in events("run") for x in re.split(r"[,+&]", e["by"])}:
        no(f"{v['reviewer']} built this. Builders do not review their own work.")
    want, got = {g["id"] for g in gates(c, "review")}, {g.get("id"): g for g in v.get("gates", [])}
    if set(got) != want:
        no(f"it must decide exactly these gates: {', '.join(sorted(want))}")
    for gid, g in got.items():
        if g.get("result") not in ("PASS", "FAIL", "UNCHECKED"):
            no(f"{gid} must be PASS, FAIL or UNCHECKED")
        if len(str(g.get("evidence", "")).split()) < 5:
            no(f"{gid} gives no evidence")
    defects = v.get("defects") or []
    if any(d.get("severity") not in SEVERITIES or not d.get("what") for d in defects):
        no("each defect needs a severity and what is wrong")
    serious = [d for d in defects if d["severity"] != "minor"]
    fails = [i for i, g in got.items() if g["result"] == "FAIL"]
    if fails and not serious:
        no("a FAIL needs a blocker or major defect behind it. Minor points alone do not send work back.")
    result = "NO-GO" if fails or serious else "INCOMPLETE" if any(g["result"] == "UNCHECKED" for g in got.values()) else "GO"
    name = f"{len(events('verdict')) + 1:02d}-{who[:30]}-{result.lower()}.json"
    write(os.path.join(P["verdicts"], name), json.dumps(v, indent=2) + "\n")
    log("verdict", f"## Review by {v['reviewer']}: {result}\n" + "\n".join(f"- {d['severity']}: {d['what']}" for d in defects),
        base=base, version=ver, reviewer=v["reviewer"], result=result,
        gates={i: g["result"] for i, g in got.items()}, defects=defects, file=name)
    print(f"Recorded {result} from {v['reviewer']}")
    if serious:
        print("Where a script could have caught a defect, add a gate for it: unlock, add, lock, prove.")
    save_status(c)
    show(compute(c))


def cmd_approve(a):
    c = load_contract()
    base = need_lock(c)
    g = next((g for g in gates(c, "human") if g["id"] == a.gate), None) or die(f"{a.gate} is not a human gate")
    s = compute(c)
    if s["state"] != "NEEDS-APPROVAL":
        die(f"Not ready for approval: {s['state']}. {s['next']}", 1)
    log("approve", f"- {a.by} approved {a.gate}: \"{a.words}\". Allows: {g['authorizes']}", base=base,
        version=version(c), gate=a.gate, by=a.by, words=a.words)
    print(f"Recorded. This allows: {g['authorizes']}. Nothing else.")
    save_status(c)
    show(compute(c))


def cmd_hold(a):
    c = load_contract()
    log(a.cmd, f"- {a.cmd}: {a.reason}" + (f". Needs: {a.needs}" if a.cmd == "block" else ""), reason=a.reason,
        needs=getattr(a, "needs", None))
    save_status(c)
    show(compute(c))


def cmd_resume(a):
    c = load_contract()
    log("resume")
    own()
    print("\n".join(read(P["log.md"]).strip().splitlines()[-24:]))
    print("\n" + read(P["learnings.md"]).strip())
    show(compute(c))


def cmd_extend(a):
    c = load_contract()
    log("extend", f"- {a.by} added {a.loops} loops: \"{a.words}\"", loops=a.loops, by=a.by, words=a.words)
    print(f"Budget is now {loop_budget(c)} loops.")


# ------------------------------------------------------------------ status

def compute(c):
    ev, base, ver = events(), base_of(c), version(c)
    numbers = loop_numbers()
    s = {"version": ver, "loops": len(numbers), "budget": loop_budget(c), "results": {}, "scores": {}, "looks": {},
         "review": None, "approvals": {}, "measured": False, "best": None}

    def done(state, nxt):
        s["state"], s["next"] = state, nxt
        return s

    locks = [e for e in ev if e["event"] in ("lock", "unlock")]
    if not locks or locks[-1]["event"] == "unlock":
        return done("NOT-LOCKED", "settle the open questions, finish contract.json, then gate.py lock --reason WHY")
    if locks[-1]["base"] != base:
        return done("RULES-CHANGED", "a locked rule or frozen file changed; put it back, or unlock with a reason")
    hold = [e for e in ev if e["event"] in ("block", "pause", "resume")]
    if hold and hold[-1]["event"] == "block":
        return done("BLOCKED", f"{hold[-1]['reason']}. Needs: {hold[-1]['needs']}. Then gate.py resume")
    if hold and hold[-1]["event"] == "pause":
        return done("PAUSED", f"{hold[-1]['reason']}. Carry on with gate.py resume")
    missing = [g["id"] for g in gates(c, "check", "score") if g["id"] not in proofs(c)]
    if missing:
        return done("NOT-PROVEN", "gate.py prove (" + ", ".join(missing) + ")")
    w = climb(c, base)
    s["climb"], left = w, s["budget"] - s["loops"]
    if w["best"]:
        s["best"] = numbers[w["best"]["version"]]
    here = [e for e in ev if e["event"] == "run" and e["base"] == base and e["version"] == ver]
    if not here:
        if ver not in numbers and left <= 0:
            return done("STOPPED", "all loops used; gate.py restore best, then report what is still open")
        if ver == baseline(c) and not numbers:
            return done("BUILD", ("" if events("access") else "ask for everything the build needs at once: gate.py access. Then ")
                        + "build the first version, then gate.py run")
        return done("NEEDS-RUN", "gate.py run --by WHO --approach NAME --tried WHAT")
    now = here[-1]
    s["results"], s["scores"] = now["results"], now["scores"]
    broken = [k for k, r in s["results"].items() if r == "ERROR"]
    if broken:
        return done("CHECK-BROKEN", "repair the check itself: " + ", ".join(broken))
    flaky = [k for k in s["results"] if {"PASS", "FAIL"} <= {e["results"].get(k) for e in here}]
    if flaky:
        return done("CHECK-BROKEN", ", ".join(flaky) + " passed and failed on the same version; make it repeatable")
    short = unmet(c, now)
    flat = w["same"] >= patience(c)
    if short or open_scores(c):
        settled = not short and open_scores(c) and (w["stale"] >= patience(c) or left <= 0)
        if settled and not w["other"] and left > 0:  # polishing the winner is not proof that nothing beats it
            return done("CHANGE-APPROACH", f"'{w['approach']}' has levelled off. gate.py learn what it taught, restore best "
                                           f"(loop {s['best']}), then give a different idea a fair try before settling")
        if settled:
            for g in open_scores(c):
                b0 = proofs(c)[g["id"]].get("baseline")
                if b0 is not None and gain(g, w["best"]["scores"][g["id"]], b0) <= step_of(c, g):
                    return done("STOPPED" if left <= 0 else "REPLAN", f"{g['id']} has not beaten the baseline")
            if ver != w["best"]["version"]:
                return done("NEEDS-RUN", f"levelled off; gate.py restore best (loop {s['best']}), then gate.py run --final")
        else:
            why = ("work on " + ", ".join(short)) if short else "keep improving " + ", ".join(g["id"] for g in open_scores(c))
            if left <= 0:
                return done("STOPPED", f"all loops used, still open: {', '.join(short)}. Restore best (loop {s['best']}) and report")
            if w["stale"] >= 2 * patience(c):
                return done("REPLAN", "two approaches have levelled off. Take log.md and learnings.md to the planner, then gate.py replan")
            if flat:
                return done("CHANGE-APPROACH", f"'{w['approach']}' has stopped paying. gate.py learn what it ruled out, "
                                               f"restore best (loop {s['best']}), then try a different idea")
            return done("CLIMB", f"{why}. {left} loops left")
    if "SKIPPED" in s["results"].values():
        return done("NEEDS-RUN", "gate.py run --final, to run the end-of-work checks")
    for e in ev:
        if e["event"] == "look" and e["base"] == base and e["version"] == ver:
            s["looks"][e["gate"]] = e
    bad = [k for k, e in s["looks"].items() if e["result"] == "FAIL"]
    if bad:
        return done("STOPPED" if left <= 0 else "CLIMB", "fix what you saw in " + ", ".join(bad))
    unseen = [g["id"] for g in gates(c, "look") if g["id"] not in s["looks"]]
    if unseen:
        return done("NEEDS-LOOK", "run the real thing, capture it, look at it, then gate.py look (" + ", ".join(unseen) + ")")
    s["measured"] = True
    verdicts = [e for e in ev if e["event"] == "verdict" and e["base"] == base and e["version"] == ver]
    if not verdicts:
        return done("NEEDS-REVIEW", "give gate.py brief to a fresh reviewer, then gate.py verdict FILE")
    nogo = [e for e in verdicts if e["result"] == "NO-GO"]  # a second opinion cannot erase a NO-GO on this version
    s["review"] = (nogo or verdicts)[-1]
    if nogo:
        return done("STOPPED" if left <= 0 else "CLIMB", "fix the reviewer's blocker and major defects")
    if s["review"]["result"] == "INCOMPLETE":
        return done("NEEDS-REVIEW", "some gates were UNCHECKED; find a way to check them")
    for e in ev:
        if e["event"] == "approve" and e["base"] == base and e["version"] == ver:
            s["approvals"][e["gate"]] = e
    waiting = [g for g in gates(c, "human") if g["id"] not in s["approvals"]]
    if waiting:
        return done("NEEDS-APPROVAL", "ask the person: " + "; ".join(f"{g['id']} allows: {g['authorizes']}" for g in waiting))
    return done("COMPLETE", "report it")


def show(s):
    if s["state"] == "COMPLETE" and revoke():
        print("\nThe permissions granted for this goal have been taken back.")
    best = f", best is loop {s['best']}" if s["best"] else ""
    print(f"\n{s['state']}  {s['loops']} of {s['budget']} loops used{best}\nNext: {s['next']}")


def status_text(c):
    s, numbers = compute(c), loop_numbers()
    t = [f"# {s['state']}", "", f"**Goal:** {c['goal']}  ", f"**Next:** {s['next']}  ",
         f"**Loops:** {s['loops']} of {s['budget']}, version {s['version']}", "", "| Gate | True when it passes | Now |", "|---|---|---|"]
    for g in c["gates"]:
        k = g["id"]
        if g["kind"] == "check":
            r = s["results"].get(k, "not run")
        elif g["kind"] == "score":
            goal = "level off" if g.get("target") is None else num(g["target"])
            r = f"{num(s['scores'].get(k))} (baseline {num((proofs(c).get(k) or {}).get('baseline'))}, target {goal})"
        elif g["kind"] == "look":
            e = s["looks"].get(k)
            r = f"{e['result']}: {e['saw']}" if e else "not looked at"
        elif g["kind"] == "review":
            r = s["review"]["gates"].get(k, "not reviewed") if s["review"] else "not reviewed"
        else:
            e = s["approvals"].get(k)
            r = f"{e['by']}: \"{e['words']}\"" if e else "not approved"
        t.append(f"| {k} | {g['claim']} | {r} |")
    if s.get("climb") and s["climb"]["trail"]:
        t += ["", "**The climb**", "", "| Loop | Approach | Tried | Against best |", "|---|---|---|---|"]
        for e, word, fixed, broke, keep in s["climb"]["trail"]:
            f = e["first"]
            t.append(f"| {numbers[e['version']]} | {f['approach']} | {f['tried']} | {word}{' (best)' if e is s['climb']['best'] else ''} |")
    if s["review"]:
        t += ["", f"**Review:** {s['review']['result']} by {s['review']['reviewer']} (verdicts/{s['review']['file']})", ""]
        t += [f"- {d['severity']}: {d['what']} ({d.get('where', 'no location')})" for d in s["review"]["defects"]]
    assumed = [d for d in c.get("decisions") or [] if d["by"] == "assumed"]
    if assumed:
        t += ["", "**Assumed, not confirmed by a person**", ""] + [f"- {d['question']} {d['choice']}" for d in assumed]
    calls = events("decide")
    if calls:
        t += ["", "**Decided while building**", ""] + [f"- {d['question']} {d['choice']}. {d['why']}" for d in calls]
    accepted = [g for g in gates(c, "check", "score") if g.get("covered_by") == "accepted"]
    if accepted:
        t += ["", "**Accepted blind spots**", ""] + [f"- {g['id']}: {g['blind_spot']}" for g in accepted]
    changed = events("lock")[1:]
    if changed:
        t += ["", "**Rules changed along the way**", ""] + [f"- {e['at'][:10]}: {e['reason']}" for e in changed]
    more = events("extend")
    if more:
        t += ["", "**Extra loops granted**", ""] + [f"- {e['loops']} by {e['by']}: \"{e['words']}\"" for e in more]
    return "\n".join(t + ["", "_Written by gate.py. Do not edit._", ""]), s


def save_status(c):
    text, s = status_text(c)
    write(P["STATUS.md"], text)
    return text, s


def cmd_status(a):
    text, s = save_status(load_contract())
    print(text)
    sys.exit(0 if s["state"] == "COMPLETE" else 3 if s["state"] in ("STOPPED", "BLOCKED", "PAUSED") else 1)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name, fn, *need, flags=(), choices=None):
        q = sub.add_parser(name)
        for arg in need:
            kw = {"required": True} if arg.startswith("--") else {}
            if arg == "--loops":
                kw["type"] = int
            if choices and arg in choices:
                kw["choices"] = choices[arg]
            q.add_argument(arg, **kw)
        for f in flags:
            q.add_argument(f, action="store_true")
        q.set_defaults(fn=fn)

    add("init", cmd_init, "template", flags=["--archive"])
    add("setup", cmd_setup, flags=["--remove"])
    add("lock", cmd_lock, "--reason")
    add("unlock", cmd_unlock, "--reason")
    add("prove", cmd_prove)
    add("access", cmd_access, flags=["--grant", "--revoke"])
    add("run", cmd_run, "--by", "--approach", "--tried", flags=["--final"])
    add("look", cmd_look, "--gate", "--evidence", "--saw", "--result", choices={"--result": ["PASS", "FAIL"]})
    add("restore", cmd_restore, "to")
    add("diff", cmd_diff)
    add("learn", cmd_learn, "text")
    add("decide", cmd_decide, "question", "--choice", "--why")
    add("replan", cmd_replan, "--notes")
    add("brief", cmd_brief)
    add("verdict", cmd_verdict, "file")
    add("approve", cmd_approve, "--gate", "--by", "--words")
    add("block", cmd_hold, "--reason", "--needs")
    add("pause", cmd_hold, "--reason")
    add("resume", cmd_resume)
    add("extend", cmd_extend, "--loops", "--by", "--words")
    add("status", cmd_status)
    a = p.parse_args()
    if undo_swap():
        print("A previous command was cut off while testing a known-bad version. Your files are back as they were.",
              file=sys.stderr)
    a.fn(a)


if __name__ == "__main__":
    main()
