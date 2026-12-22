# Prove It

**A verification-gated way of working for coding agents. Hand this file to your agent once. After that, `/prove start @spec.md` builds a technical spec one milestone at a time and shows proof at every step.**

It works in Grok Build (the desktop app that used to be Cursor, and the terminal) and in Codex. Other coding agents can use it without the automatic hooks. Normal conversations are not affected.

## For the person

1. Save this file in the root of your project as `PROVE_IT.md`. The project must be a git repository with at least one commit, and Python 3.8 or newer must be installed.
2. Paste this to your agent, in agent mode:

   > Set up the workflow in PROVE_IT.md. Follow "For the agent" step by step. Do not retype the code in it, unpack it. Do not start building anything else.

3. When it asks you to trust the project's hooks, look at them and approve them. Then open a new conversation and type `/prove demo`, which shows the gates refusing bad work.

| Type | To |
|---|---|
| `/prove start @spec.md` | build the spec through to the end |
| `/prove start @spec.md checkpoint` | the same, waiting for you after each milestone |
| `/prove status` | see where it is |
| `/prove resume` | carry on in a new conversation |
| `/prove cancel` | stop the run |
| `/prove doctor` | see what is installed and which hooks have really run |
| `/prove demo` | watch every gate work on a throwaway example |

**How it goes**

```text
spec -> criteria, each quoting the spec -> critic reviews the plan -> locked, every check shown to fail first
     -> build a milestone -> checks (fail: back) -> verifier and critic, separately (block: back) -> proof
     -> next milestone ... -> everything again on the finished work -> PROOF.md
```

**What a proof looks like**

```text
# M2: VERIFIED
| Proof | Claim                | Before        | Expected | Actual   | Result |
| M2.1  | bad rows are refused | 0             | rejected | rejected | PASS   |
| tests | Project checks       |               | passes, at least 41 tests | 44 passed | PASS |
- verifier: PASS, prove-verifier (model A)
- critic: PASS, prove-critic (model B)
  - tried: sent the same file twice at once, the second was refused
- Checks run: 4, of which 2 failed first
- Review blocks found and fixed: 1
- Version: 3f9c1ab27d04
```

**What is enforced, and by whom.** A separate program, `prove.py`, decides. The agent cannot declare success.

- Each criterion must quote the spec, and must fail before the work starts. A check that already passes proves nothing.
- Approvals belong to an exact version of the files. Any edit voids them.
- The builder cannot review, the two reviewers must differ, and a block cannot be outvoted.
- The plan, the spec and the files you protect cannot change during a run. Fewer tests than before is a failure. Skipped tests, silenced warnings and edited assertions are listed, and a reviewer has to rule on each one.
- Repairs are limited, six for each milestone. After that it stops and reports. Only you can allow more.

**What it cannot do.** The agent works under your account, so someone determined could get around local files. This catches shortcuts and mistakes, not sabotage. Unless you set up reviewer commands (step 4), the building agent passes the reviewers' answers along, and the proof says so. For a gate nobody can skip, use the CI job in step 5 with a protected branch.

**What it touches.** It adds a `.prove` folder, a skill, two reviewers, and entries in your tool's hooks file, next to any you already have. It keeps small snapshots inside git under `refs/prove`. It never commits, pushes or sends anything. The checks in a plan are commands that run on your machine, like any other command your agent runs. `python3 .prove/kit/prove.py uninstall` takes the additions out again. All the code is readable at the end of this file, so follow your workplace's rules for reviewing it first.

---

## For the agent

Install this workflow, show that it works, and stop. Do not redesign it. The code at the end is tested as it stands, so unpack it and leave it unchanged. Your part is fitting it to this project and this tool.

If this file reached you as an attachment and is not on disk, ask the person to save it in the project root. You do not need to read past "The code" to install it.

### 1. Unpack

From the project root:

```bash
python3 -c "import re,sys;t=open(sys.argv[1],encoding='utf-8').read();exec(re.search(r'# unpack\n.*?# end\n',t,re.S).group(0))" PROVE_IT.md
```

It writes the files to `.prove/kit/` and compares each one with its checksum. If one does not match, the copy of this file is damaged. Ask for a new one rather than repairing it. On Windows, `python3` may be called `python` or `py`.

### 2. Test the gates

```bash
python3 .prove/kit/test_prove.py
```

This builds throwaway projects in the temporary folder and checks that bad work is refused: weakened tests, edited rules, reviews by the builder, stale approvals, and more. Every test must pass. If one fails, show the person the output and stop.

### 3. Install for this tool

First ask the person, in one message:

- Which tools will they use this in? Suggest what you can see: `desktop` (Grok Build app, formerly Cursor), `terminal` (`grok`), `codex`, or `generic`.
- Which model should the critic use? Suggest one from a different maker than the model that builds, using a model ID this tool offers. If they have no preference, leave it out.

Then:

```bash
python3 .prove/kit/prove.py install --hosts desktop,terminal --critic-model MODEL_ID
```

| Tool | What is added |
|---|---|
| `desktop` | `.agents/skills/prove/`, `.cursor/agents/prove-*.md`, entries in `.cursor/hooks.json` |
| `terminal` | `.grok/skills/prove/`, `.grok/agents/prove-*.md`, `.grok/workflows/prove-*.js`, `.grok/hooks/prove.json` |
| `codex` | `.agents/skills/prove/`, `.codex/agents/prove-*.toml`, entries in `.codex/hooks.json` |
| `generic` | `.agents/skills/prove/` only |

Existing hooks are kept. Running it again is safe.

Then look at how this tool actually behaves, because these details change between versions:

- If the tool does not find skills in that folder, move the skill to where it looks, or add one line to its instruction file (`AGENTS.md` or similar): "When the person types /prove, read `.agents/skills/prove/SKILL.md` and follow it."
- If the tool has no subagents, use `prove judge` with reviewer commands, or a separate conversation for each reviewer.
- If its hooks use another format, point them at `prove.py hook stop`, `hook pre-tool` and `hook session-start`, with the closest `--host`. They read JSON from standard input and answer in JSON.
- Without hooks everything still works. The agent is just not sent back automatically when it stops early.

### 4. Fit it to the project

- Find the commands this project uses for tests, types, lint and build. Run each one once. Write them, with a pattern that reads the number of tests that passed, as a ready `regression` list in `.prove/learnings.md`. Later plans start from that.
- Check that those commands leave the project's files alone. Output folders they write to should be in `.gitignore`.
- Optional, and stronger: if this tool or another one here can be run without a conversation from the command line, put a command for each reviewer in `.prove/config.json`. `prove judge` then starts the reviewers itself, and their answers do not pass through the building agent. The brief arrives on standard input, and `{packet}` stands for its path. Use the read-only mode, and check the exact flags in the tool's own help:

  ```json
  {"reviewers": {"verifier": "TOOL READ_ONLY_FLAGS", "critic": "OTHER_TOOL READ_ONLY_FLAGS"}}
  ```

### 5. Offer the merge gate

Ask whether they want CI to run the proofs again on every pull request. If they do, and they use GitHub:

```bash
python3 .prove/kit/prove.py install --hosts SAME_AS_BEFORE --critic-model SAME_AS_BEFORE --ci github
```

Add the project's setup steps to `.github/workflows/prove.yml`. Tell them two things only they can do: commit `.prove/runs`, which holds the plans, proofs and full command outputs, after checking there is nothing private in it, and make the `prove` job required on the protected branch. For other CI systems, the step is `python3 .prove/kit/prove.py ci`.

### 6. Show it live

The tests in step 2 cover the program. Only a live run shows that this tool really calls the hooks.

1. Ask the person to review and trust the project's hooks if the tool requires it. In the Grok Build terminal that is `/hooks-trust`, and `/hooks` lists what is loaded. In Codex it is `/hooks`. In the desktop app, look at Hooks in the settings.
2. Ask them to open a new conversation and type `/prove demo`.

The demo tries to edit a protected file, tries to stop early, then goes through both reviews to a finished proof. An ordinary edit should go through untouched. Afterwards `/prove doctor` shows which hooks have run. If one says "not seen yet", say so plainly and check, in this order: is the hook trusted, was a new conversation opened, does the tool list the hook, does the path in its command work from where the tool runs it (replace it with a full path if not).

### 7. Report

Tell the person what was installed and where, how many tests passed, what the live demo showed, and anything that is not working. Do not say the hooks work until `doctor` has seen them run. Then leave it until they type `/prove start`.

---

## The code

Plain text, no dependencies. The first block unpacks the others.

```python
# unpack
import hashlib, os
found = re.findall(r"<!-- file: (\S+) sha256: (\w+) -->\n`{6}\w*\n(.*?)\n`{6}\n", t, re.S)
good = [n for n, h, x in found if hashlib.sha256((x + "\n").encode()).hexdigest() == h]
bad = sorted({n for n, h, x in found} - set(good))
if bad or len(found) != 7:
    sys.exit("This copy of the file is damaged: " + (", ".join(bad) or "some of it is missing"))
os.makedirs(os.path.join(".prove", "kit"), exist_ok=True)
for n, h, x in found:
    with open(os.path.join(".prove", "kit", n), "w", encoding="utf-8", newline="\n") as f:
        f.write(x + "\n")
print("Unpacked and checked: " + ", ".join(n for n, h, x in found))
# end
```

### prove.py

Decides what is proven.

<!-- file: prove.py sha256: 18503b90fd54154ab487d79f2afce817d6d6034f2d25aaf38a91fddeaa384418 -->
``````python
#!/usr/bin/env python3
"""prove.py - decides whether work on a technical spec is proven, one milestone at a time.

The coding agent builds. This program runs the checks, compares expected with
actual, ties every approval to the exact files it covers, and alone says when a
milestone is verified. Python 3.8+ and git, nothing else.

Set up     install [--hosts desktop,terminal,codex,generic | auto] [--critic-model ID] [--ci github]
           doctor | uninstall
           demo [--clean]           a tiny practice run, to see every gate work in your tool
Plan       start SPEC [--checkpoint] | lock [--skip-plan-review WHY]
Work       check --by NAME --tried WHAT
           look ID --file PATH --saw WHAT
           packet [plan]            write the reviewers' briefs
           review FILE              record one reviewer's JSON verdict
           judge [verifier|critic]  have this program run the reviewers itself
           diff                     every change since the run began
Notes      learn TEXT | decide QUESTION --choice C --why W
Control    status | resume [RUN] | cancel [RUN] | block --reason R --needs N
           approve --by B --words W | extend --repairs N --by B --words W
CI         ci                       run every proof again from the last finished run

Exit codes: 0 done or fine, 1 keep going, 2 refused, 3 waiting for a person.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys

KIT = os.path.dirname(os.path.abspath(__file__))
ROLES = ("verifier", "critic")
SEVERITIES = ("blocker", "major", "minor")
REPAIRS = 6
HOLDS = 3  # reminders with nothing new recorded before the stop hook lets go


def sh(args, **kw):
    return subprocess.run(args, capture_output=True, text=True, errors="replace", **kw)


def find_root():
    p = sh(["git", "rev-parse", "--show-toplevel"], cwd=os.environ.get("PROVE_ROOT") or os.getcwd())
    return os.path.realpath(p.stdout.strip()) if p.returncode == 0 else None


ROOT = find_root()
HOME = os.path.join(ROOT or os.getcwd(), ".prove")


def die(msg, code=2):
    print(msg, file=sys.stderr)
    sys.exit(code)


def read(path, default=""):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return default


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def load(path, default=None):
    text = read(path)
    if not text:
        return default
    try:
        return json.loads(text)
    except ValueError as e:
        die(f"{os.path.relpath(path, ROOT)} is not valid JSON: {e}")


def sha(text):
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()


def norm(name):
    return re.sub(r"[^a-z0-9]+", "", str(name).lower())


def flat(text):
    return re.sub(r"\s+", " ", re.sub(r"[*_`#>|]+", "", text)).strip().lower()


def table(head, rows):
    cell = lambda x: str(x).replace("|", "\\|").replace("\n", " ")[:160]
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
                     + ["| " + " | ".join(cell(c) for c in r) + " |" for r in rows])


# ---------------------------------------------------------------- the files

def git(*args, env=None, ok=False):
    p = sh(["git", *args], cwd=ROOT, env=env)
    if p.returncode and not ok:
        die(f"git {' '.join(args[:3])} failed: {p.stderr.strip()[-300:]}")
    return p.stdout


def snapshot():
    """The exact content of the project, as a git tree. Ignored files and our own records are left out."""
    index = os.path.join(ROOT, git("rev-parse", "--git-path", "prove-index").strip())
    env = dict(os.environ, GIT_INDEX_FILE=index)
    git("add", "-A", "--", ".", ":(exclude).prove", env=env)
    git("rm", "-r", "-q", "--cached", "--ignore-unmatch", "--", ".prove", env=env)
    return git("write-tree", env=env).strip()


def keep(tree, name):
    """Hold on to a tree so git does not tidy it away."""
    env = dict(os.environ, GIT_AUTHOR_NAME="prove", GIT_AUTHOR_EMAIL="prove@local",
               GIT_COMMITTER_NAME="prove", GIT_COMMITTER_EMAIL="prove@local")
    commit = git("commit-tree", tree, "-m", "prove snapshot", env=env).strip()
    git("update-ref", f"refs/prove/{name}", commit)


def changed(a, b, *paths):
    return [x for x in git("diff", "--name-only", "-z", a, b, "--", *paths).split("\0") if x]


class Broken:
    """Break one line on purpose, then put it back. A journal survives a crash."""

    def __init__(self, spec):
        self.path = os.path.join(ROOT, spec["file"])
        self.old = read(self.path, None)
        if self.old is None or spec["find"] not in self.old:
            die(f"break: '{spec['find']}' is not in {spec['file']}")
        self.new = self.old.replace(spec["find"], spec["replace"], 1)

    def __enter__(self):
        write(os.path.join(HOME, "journal.json"), json.dumps({"path": self.path, "text": self.old}))
        write(self.path, self.new)

    def __exit__(self, *_):
        restore_journal()


def restore_journal():
    path = os.path.join(HOME, "journal.json")
    j = load(path)
    if j:
        write(j["path"], j["text"])
        os.remove(path)
    return bool(j)


# ------------------------------------------------------------------ the run

class Run:
    def __init__(self, rid=None):
        rid = rid or read(os.path.join(HOME, "active")).strip()
        if not rid or not os.path.isdir(os.path.join(HOME, "runs", rid)):
            die("No active run. Begin with: start SPEC")
        self.id, self.dir = rid, os.path.join(HOME, "runs", rid)
        self.plan = load(self.p("plan.json"), {})
        self.events = [json.loads(x) for x in read(self.p("ledger.jsonl")).splitlines()]

    def p(self, *parts):
        return os.path.join(self.dir, *parts)

    def rel(self, *parts):
        return os.path.relpath(self.p(*parts), ROOT).replace(os.sep, "/")

    def log(self, event, note=None, **data):
        """Each line carries the hash of the one before, so an edited record shows."""
        prev = self.events[-1]["hash"] if self.events else ""
        row = {"event": event, "at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), **data}
        row["hash"] = sha(prev + json.dumps(row, sort_keys=True))
        with open(self.p("ledger.jsonl"), "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(row) + "\n")
        self.events.append(row)
        if note:
            with open(self.p("log.md"), "a", encoding="utf-8", newline="\n") as f:
                f.write(note.rstrip() + "\n\n")

    def intact(self):
        prev = ""
        for e in self.events:
            body = {k: v for k, v in e.items() if k != "hash"}
            if e["hash"] != sha(prev + json.dumps(body, sort_keys=True)):
                return False
            prev = e["hash"]
        return True

    def all(self, *kinds):
        return [e for e in self.events if e["event"] in kinds]

    def last(self, *kinds):
        return (self.all(*kinds) or [None])[-1]

    def plan_hash(self):
        return sha(json.dumps(self.plan, sort_keys=True))[:12]

    def done(self):
        return [e["milestone"] for e in self.all("verified")]

    def now(self):
        """The milestone being worked on, or 'FINAL'."""
        left = [m for m in self.plan["milestones"] if m["id"] not in self.done()]
        return left[0]["id"] if left else "FINAL"

    def base(self):
        """Where the current milestone's changes start."""
        if self.now() == "FINAL" or not self.all("verified"):
            return self.last("lock")["tree"]
        return self.all("verified")[-1]["tree"]

    def scope(self):
        """What must hold now: this milestone, the ones before it, and the project's own checks."""
        now, final = self.now(), self.now() == "FINAL"
        crit = [c for m in self.plan["milestones"] if m["id"] == now or m["id"] in self.done()
                for c in m["criteria"] if final or m["id"] == now or not c.get("slow")]
        return crit, [r for r in self.plan.get("regression") or [] if final or r.get("when") != "final"]

    def needs_review(self, tree):
        """With a single milestone, its review already covered the whole change, if nothing moved since."""
        one = self.now() == "FINAL" and len(self.plan["milestones"]) == 1
        return not (one and self.last("verified")["tree"] == tree)


# ------------------------------------------------------------------- checks

def compare(expect, actual, code):
    e = str(expect).strip()
    m = re.match(r"(==|!=|<=|>=|<|>|contains|exit)\s*(.*)$", e, re.S)
    op, want = (m.group(1), m.group(2).strip()) if m else ("==", e)
    if op == "exit":
        return str(code) == want
    if code != 0:
        return False
    if op == "contains":
        return want in actual
    if op in ("==", "!="):
        return (actual.strip() == want) == (op == "==")
    try:
        a, b = float(actual.replace(",", "")), float(want.replace(",", ""))
    except ValueError:
        return False
    return {"<=": a <= b, ">=": a >= b, "<": a < b, ">": a > b}[op]


def execute(run, item, tag):
    """Run one proof and keep its full output. Returns what actually happened, judged by nobody yet."""
    t0 = datetime.datetime.now()
    try:
        p = subprocess.run(item["run"], shell=True, cwd=ROOT, capture_output=True, text=True, errors="replace",
                           stdin=subprocess.DEVNULL, timeout=item.get("timeout", 900),
                           env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        code, out, err = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        code, out, err = -1, "", f"timed out after {item.get('timeout', 900)}s"
    lines = [x.strip() for x in (out or err).splitlines() if x.strip()]
    if item.get("read"):
        hit = re.search(item["read"], out + "\n" + err)
        actual = (hit.group(1) if hit and hit.groups() else hit.group(0)) if hit else "pattern not found"
        found = bool(hit)
    else:
        actual, found = (lines[-1] if lines else "(no output)"), True
    if code not in (0,) and not str(item.get("expect", "")).startswith("exit"):
        last = [x.strip() for x in err.splitlines() if x.strip()] or lines
        actual = f"exit {code}: {last[-1] if last else 'no output'}"
    elif str(item.get("expect", "")).startswith("exit"):
        actual = f"exit {code}"
    text = f"$ {item['run']}\n{out}{err}\n[exit {code}]\n"
    name = f"{tag}-{re.sub(r'[^A-Za-z0-9.-]', '_', item['id'])}.txt"
    write(run.p("evidence", name), text)
    return {"id": item["id"], "code": code, "actual": actual[:300], "found": found, "log": name, "sha": sha(text)[:12],
            "broken": code in (-1, 126, 127), "seconds": round((datetime.datetime.now() - t0).total_seconds(), 1)}


def run_criterion(run, c, tag):
    r = execute(run, c, tag)
    r.update(expect=str(c["expect"]), ok=r["found"] and compare(c["expect"], r["actual"], r["code"]))
    return r


def run_regression(run, g, tag):
    r = execute(run, {**g, "expect": "exit 0"}, tag)
    r["ok"], r["count"] = r["code"] == 0, None
    if g.get("count"):
        hits = re.findall(g["count"], read(run.p("evidence", r["log"])))
        r["count"] = sum(int(h.replace(",", "")) for h in hits) if hits else 0
    return r


SIGNALS = [
    (r"\b(it|test|describe|context|suite)\.(skip|only|todo|fixme)\b|\b(xit|xdescribe|xtest|fit|fdescribe)\(", "test skipped or singled out"),
    (r"@pytest\.mark\.(skip|xfail)|pytest\.skip\(|@unittest\.skip|\bt\.Skip\(|@Ignore\b|@Disabled\b|#\[ignore", "test skipped"),
    (r"eslint-disable|@ts-ignore|@ts-nocheck|@ts-expect-error|#\s*type:\s*ignore|#\s*noqa|//\s*nolint|@SuppressWarnings|rubocop:disable", "warning silenced"),
    (r"\|\|\s*true\b|--passWithNoTests|--no-verify|continue-on-error:\s*true|--exit-zero", "failure ignored"),
    (r"expect\(true\)\.|assert True\b|assertTrue\(true\)|assert 1 == 1", "test that cannot fail"),
    (r"except(\s+Exception)?\s*:\s*pass\b|catch\s*(\(\w*\))?\s*\{\s*\}", "error swallowed")]
TESTISH = re.compile(r"(^|/)(tests?|__tests__|spec|e2e)(/|$)|[._-](test|spec)\.|(^|/)test_", re.I)
CONFIGISH = re.compile(r"(^|/)(package\.json|pyproject\.toml|pytest\.ini|tox\.ini|setup\.cfg|conftest\.py|Makefile|tsconfig[^/]*\.json|"
                       r"(jest|vitest|playwright|babel|webpack|vite)\.config\.\w+|\.?eslint[^/]*|ruff\.toml|mypy\.ini|\.coveragerc|codecov\.ya?ml)$|"
                       r"(^|/)\.github/workflows/|(^|/)\.gitlab-ci\.yml$|(^|/)\.(cursor|grok|codex)/")


def signals(a, b):
    """Changes that are often innocent and sometimes how a check gets weakened. A reviewer must explain each one."""
    out = []
    for line in git("diff", "--name-status", "-z", "--no-renames", a, b).replace("\0", "\n").strip().split("\n"):
        out.append(line)
    pairs, found = list(zip(out[0::2], out[1::2])), []
    for status, path in pairs:
        if status == "D" and TESTISH.search(path):
            found.append((path, "test file deleted"))
        elif status == "M" and TESTISH.search(path):
            gone = [x for x in git("diff", "-U0", a, b, "--", path).splitlines()
                    if x.startswith("-") and re.search(r"assert|expect|should|require\.|\bEqual\(", x)]
            if gone:
                found.append((path, f"{len(gone)} existing assertion lines changed or removed"))
        if CONFIGISH.search(path) and status != "A":
            found.append((path, "changes how checks run"))
    path = None
    for line in git("diff", "-U0", a, b).splitlines():
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
        elif path and line.startswith("+") and not path.endswith((".md", ".txt")):
            found += [(path, f"{what}: {line[1:].strip()[:90]}") for pattern, what in SIGNALS if re.search(pattern, line)]
    return [{"id": f"T{i}", "where": w, "what": x} for i, (w, x) in enumerate(dict.fromkeys(found), 1)]


# --------------------------------------------------------------------- plan

TEMPLATE = {
    "goal": "<WHAT THE USER CAN DO WHEN THIS IS DONE>",
    "decisions": [{"question": "<QUESTION THE SPEC LEFT OPEN?>", "choice": "<ANSWER>", "by": "person or assumed"}],
    "protected": ["<FILES THAT DECIDE WHAT PASSES, SUCH AS tests/acceptance/**>"],
    "milestones": [{"id": "M1", "title": "<A USEFUL STEP>", "criteria": [
        {"id": "M1.1", "spec": "<WORDS COPIED FROM THE SPEC>", "claim": "<WHAT IS TRUE>",
         "run": "<COMMAND THAT SHOWS IT>", "read": "<OPTIONAL PATTERN WITH ONE GROUP>", "expect": "<VALUE>"}]}],
    "regression": [{"id": "tests", "run": "<FULL TEST COMMAND>", "count": "<PATTERN FOR THE NUMBER THAT PASSED>"}],
    "repairs": REPAIRS}


def lint(run):
    plan, bad = run.plan, []
    left = sorted(set(re.findall(r"<[A-Z][A-Z ,?./*]{5,}[^<>]*>", json.dumps(plan))))
    if left:
        bad.append("not filled in: " + "; ".join(left[:5]))
    for k in ("goal", "milestones"):
        if not plan.get(k):
            bad.append(f"'{k}' is missing")
    if not plan.get("regression") and not plan.get("no_regression"):
        bad.append("list the project's own checks in 'regression', or say why there are none in 'no_regression'")
    spec, ids = flat(read(run.p("spec.md"))), []
    for m in plan.get("milestones") or []:
        ids.append(m.get("id"))
        if not m.get("criteria"):
            bad.append(f"{m.get('id')}: a milestone needs at least one criterion")
        for c in m.get("criteria") or []:
            n = c.get("id", "?")
            ids.append(n)
            if not c.get("claim"):
                bad.append(f"{n}: say what is true when it passes ('claim')")
            if len(flat(c.get("spec", ""))) < 8 or flat(c.get("spec", "")) not in spec:
                bad.append(f"{n}: 'spec' must be words copied from the spec, so the claim can be traced")
            if c.get("kind") != "look" and (not c.get("run") or "expect" not in c):
                bad.append(f"{n}: needs 'run' and 'expect'")
            if c.get("already_true") and not all(isinstance((c.get("break") or {}).get(k), str) for k in ("file", "find", "replace")):
                bad.append(f"{n}: already true, so add 'break' (file, find, replace) to show the check can fail")
    if len(ids) != len(set(ids)) or None in ids:
        bad.append("every milestone and criterion needs its own id")
    for r in plan.get("regression") or []:
        if not r.get("id") or not r.get("run"):
            bad.append("each regression check needs 'id' and 'run'")
    return bad


def uncovered(run):
    """Spec lines that read like requirements but that no criterion quotes."""
    quotes = [flat(c["spec"]) for m in run.plan["milestones"] for c in m["criteria"]]
    out = []
    for line in read(run.p("spec.md")).splitlines():
        t = flat(re.sub(r"^\s*([-*+]|\d+[.)])\s*(\[.\])?", "", line))
        if len(t) > 12 and (re.search(r"\b(must|shall|should|required?|cannot|never|always|only)\b", t) or re.match(r"\s*([-*+]\s*\[.\]|\d+[.)])", line)):
            if not any(q in t or t in q for q in quotes):
                out.append(line.strip()[:200])
    return out


def cmd_start(a):
    if not ROOT:
        die("This needs a git repository. Run `git init` and commit first.")
    if sh(["git", "rev-parse", "-q", "--verify", "HEAD"], cwd=ROOT).returncode:
        die("Make a first commit, so there is something to compare against.")
    src = os.path.join(os.getcwd(), a.spec)
    if not read(src).strip():
        die(f"No spec at {a.spec}")
    current = read(os.path.join(HOME, "active")).strip()
    if current and state(Run(current))["state"] not in ("COMPLETE", "CANCELLED"):
        die(f"Run {current} is not finished. Use `resume`, or `cancel` it first.")
    slug = re.sub(r"[^a-z0-9]+", "-", os.path.splitext(os.path.basename(a.spec))[0].lower()).strip("-")[:30] or "spec"
    rid, n = f"{datetime.date.today():%m%d}-{slug}", 2
    while os.path.exists(os.path.join(HOME, "runs", rid)):
        rid, n = f"{datetime.date.today():%m%d}-{slug}-{n}", n + 1
    base = os.path.join(HOME, "runs", rid)
    write(os.path.join(base, "spec.md"), read(src))
    write(os.path.join(base, "plan.json"), json.dumps(TEMPLATE, indent=2) + "\n")
    write(os.path.join(base, "ledger.jsonl"), "")
    write(os.path.join(base, "log.md"), f"# Log for {rid}\n\n")
    write(os.path.join(HOME, "active"), rid + "\n")
    housekeeping()
    run = Run(rid)
    run.log("start", spec=os.path.relpath(src, ROOT).replace(os.sep, "/"), checkpoint=a.checkpoint)
    print(f"Run {rid}. Turn the spec into {run.rel('plan.json')}, then: packet plan")
    past = [x for x in read(os.path.join(HOME, "learnings.md")).splitlines() if x.startswith("- ")]
    if past:
        print("Learned in earlier runs:\n" + "\n".join(past[-20:]))


def housekeeping():
    write(os.path.join(HOME, ".gitignore"), "owner.json\nheartbeat.json\njournal.json\nactive\ntmp/\n__pycache__/\n")
    if not os.path.exists(os.path.join(HOME, "learnings.md")):
        write(os.path.join(HOME, "learnings.md"), "# Learnings\n\nTrue things worth knowing next time. Merge or delete lines that stop helping.\n\n")


def cmd_lock(a):
    run = Run()
    if run.last("lock"):
        die("Already locked. The plan cannot change during a run. If it is wrong, tell the person, cancel, and start again.")
    bad = lint(run)
    if bad:
        die("The plan is not ready:\n  - " + "\n  - ".join(bad))
    seen = [e for e in run.all("plan-review") if e["plan"] == run.plan_hash()]
    if a.skip_plan_review:
        run.log("plan-review", plan=run.plan_hash(), ok=True, skipped=a.skip_plan_review, findings=[])
    elif not seen or not seen[-1]["ok"]:
        die("The plan needs an independent look first: packet plan, give it to the critic, then review FILE.")
    tree = snapshot()
    keep(tree, f"{run.id}/start")
    before, rows, weak = {}, [], []
    for m in run.plan["milestones"]:
        for c in m["criteria"]:
            if c.get("kind") == "look":
                before[c["id"]] = "not looked at"
                continue
            r = run_criterion(run, c, "before")
            before[c["id"]] = r["actual"]
            if not r["ok"]:
                rows.append((c["id"], c["claim"], c["expect"], r["actual"], "fails now, good"))
            elif not c.get("already_true"):
                weak.append(f"{c['id']} already passes, so it proves nothing. Sharpen it, or set 'already_true' and 'break'")
            else:
                with Broken(c["break"]):
                    b = run_criterion(run, c, "broken")
                rows.append((c["id"], c["claim"], c["expect"], r["actual"], "true today, fails when broken" if not b["ok"] else "?"))
                if b["ok"]:
                    weak.append(f"{c['id']} still passes when the code is broken, so it proves nothing")
    counts = {}
    for g in run.plan.get("regression") or []:
        r = run_regression(run, g, "before")
        counts[g["id"]] = r["count"]
        if not r["ok"] and not g.get("known_failing"):
            weak.append(f"{g['id']} fails before any work ({r['actual']}). Fix that first, or explain it in 'known_failing'")
        if g.get("count") and not r["count"]:
            weak.append(f"{g['id']}: 'count' found no number in the output")
    print(table(["Proof", "Claim", "Expected", "Now", ""], rows))
    if weak:
        die("\nNot locked:\n  - " + "\n  - ".join(weak))
    if snapshot() != tree:
        die("A check changed the project's files. Checks must only read, or write to ignored folders.")
    run.log("lock", f"## Plan locked\n{len(rows)} proofs, each shown to fail first.", plan=run.plan_hash(), tree=tree, before=before, counts=counts, kit=kit_hash())
    show(run)


# --------------------------------------------------------------------- work

def kit_hash():
    return sha(read(os.path.join(KIT, "prove.py")))[:12]


def guard(run):
    """Things that make any result meaningless."""
    if not run.intact():
        die("TAMPERED: the record of this run was edited. Nothing after that can be trusted. Tell the person.")
    lock = run.last("lock")
    if not lock:
        die("The plan is not locked yet.")
    if lock["plan"] != run.plan_hash():
        die("TAMPERED: plan.json changed after it was locked. Put it back, or tell the person and start again.")
    if lock["kit"] != kit_hash():
        die("TAMPERED: prove.py changed during this run. Put it back, or tell the person.")


def touched_protected(run, tree):
    guarded = [f":(glob){p}" for p in run.plan.get("protected") or []] + [run.last("start")["spec"]]
    return changed(run.last("lock")["tree"], tree, *guarded)


def cmd_check(a):
    run = Run()
    guard(run)
    s = state(run)
    if s["state"] in ("STOPPED", "BLOCKED", "CANCELLED", "COMPLETE", "WAITING"):
        die(f"{s['state']}: {s['next']}", 3)
    tree, now = snapshot(), run.now()
    bad = touched_protected(run, tree)
    if bad:
        die("Refused: these files decide what passes and must stay as they were: " + ", ".join(bad)
            + "\nPut them back with: git checkout " + run.last("lock")["tree"][:12] + " -- " + " ".join(bad))
    lock, n = run.last("lock"), len(run.all("check")) + 1
    crit, regs = run.scope()
    results = [run_criterion(run, c, f"{n:03d}") for c in crit if c.get("kind") != "look"]
    for g in regs:
        r = run_regression(run, g, f"{n:03d}")
        was = lock["counts"].get(g["id"])
        r["expect"] = "passes" + (f", at least {was} tests" if was else "")
        r["actual"] = (f"{r['count']} passed" if r["count"] is not None and r["ok"] else "passes" if r["ok"] else r["actual"])
        if r["ok"] and was and r["count"] < was:
            r["ok"], r["actual"] = False, f"only {r['count']} tests ran, there were {was}"
        if not r["ok"] and g.get("known_failing") and r["code"] != 0:
            r["ok"], r["actual"] = True, f"fails as it did before: {g['known_failing']}"
        results.append(r)
    if snapshot() != tree:
        die("A check changed the project's files. Checks must only read, or write to ignored folders.")
    keep(tree, f"{run.id}/{n:03d}")
    good = all(r["ok"] for r in results)
    text = table(["Proof", "Before", "Expected", "Actual", "Result"],
                 [(r["id"], lock["before"].get(r["id"], ""), r["expect"], r["actual"], "PASS" if r["ok"] else "FAIL") for r in results])
    run.log("check", f"## {now}, check {n}: {'pass' if good else 'fail'}\n- Built by: {a.by}\n- Tried: {a.tried}\n\n{text}",
            milestone=now, tree=tree, by=a.by, tried=a.tried, ok=good, results=results)
    print(text)
    for r in results:
        if not r["ok"]:
            print(f"\n{r['id']} full output: {run.rel('evidence', r['log'])}\n" + read(run.p("evidence", r["log"]))[-700:])
    show(run)


def cmd_look(a):
    run = Run()
    guard(run)
    ids = [c["id"] for c in run.scope()[0] if c.get("kind") == "look"]
    if a.id not in ids:
        die(f"{a.id} is not something to look at in this milestone" + (f". Expected one of: {', '.join(ids)}" if ids else ""))
    path, tree = os.path.join(os.getcwd(), a.file), snapshot()
    if not os.path.isfile(path) or not os.path.getsize(path):
        die(f"No evidence at {a.file}. Save a screenshot or output from the running result.")
    files = [os.path.join(ROOT, f) for f in changed(run.base(), tree)]
    newest = max([os.path.getmtime(f) for f in files if os.path.exists(f)] or [0])
    if os.path.getmtime(path) < newest:
        die("That evidence is older than the code. Capture it again.")
    if len(a.saw.split()) < 6:
        die("Describe what is in it, not just that it is fine.")
    name = f"{a.id}-{tree[:8]}{os.path.splitext(path)[1]}"
    os.makedirs(run.p("evidence"), exist_ok=True)
    shutil.copyfile(path, run.p("evidence", name))
    run.log("look", f"- Looked at {a.id}: {a.saw} ({name})", id=a.id, tree=tree, saw=a.saw, file=name)
    show(run)


# ------------------------------------------------------------------ reviews

def shape(role, tree, crit, sig):
    s = {"role": role, "reviewer": "your agent name and model", "version": tree[:12],
         "criteria": [{"id": c["id"], "result": "PASS, FAIL or UNCHECKED", "evidence": "what you read or ran, with file and line"} for c in crit],
         "findings": [{"severity": "blocker, major or minor", "where": "file:line", "what": "what is wrong", "repro": "how to see it"}]}
    if role == "critic":
        s["attacks"] = ["a way you tried to break it, and what happened (at least three)"]
    if sig:
        s["signals"] = [{"id": x["id"], "ok": "true or false", "why": "why this change is legitimate, or is not"} for x in sig]
    return json.dumps(s, indent=2)


RULES = """- Judge the files as they are now. Read anything. Change nothing.
- Think for yourself. A passing test, a comment or another agent's word is a claim to check.
- blocker: users are harmed or the spec is not met. major: something is wrong, unsafe or unproven.
  minor: everything else, five at most. Minor points never send work back.
- Report only what you confirmed, with file and line. If you could not check something, say UNCHECKED and why.
- Answer with only the JSON below, filled in."""


def cmd_packet(a):
    run = Run()
    if a.what == "plan":
        bad = lint(run)
        if bad:
            die("The plan is not ready:\n  - " + "\n  - ".join(bad))
        miss = uncovered(run)
        write(run.p("packets", "plan.md"), f"""You are the critic, reviewing a plan before any code is written. You did not write it.
Read the spec ({run.rel('spec.md')}) and the plan ({run.rel('plan.json')}).

Look for, in this order:
1. Requirements in the spec that no criterion proves.
2. Criteria that could pass while the requirement is not met.
3. Expected values that do not follow from the spec.
4. Missing unhappy paths: bad input, repeats, partial failure, permissions, limits.
5. Files that decide what passes but are not in "protected".

{"Lines that read like requirements and are not quoted by any criterion. Say whether each one matters:" if miss else "Every requirement-like line is quoted by a criterion."}
{chr(10).join('- ' + x for x in miss)}

{RULES}

{json.dumps({"role": "plan", "reviewer": "your agent name and model", "version": run.plan_hash(), "findings": [{"severity": "blocker, major or minor", "where": "spec line or criterion id", "what": "what is missing or weak", "repro": "a result that would wrongly pass"}]}, indent=2)}
""")
        print(f"Give this to the critic: {run.rel('packets', 'plan.md')}\nThen: review FILE")
        return
    guard(run)
    s = state(run)
    if not s["measured"]:
        die(f"Not ready for review. {s['state']}: {s['next']}", 1)
    make_packets(run, s["tree"])
    print("Give each reviewer only its own packet, at the same time:")
    for role in ROLES:
        print("  " + run.rel("packets", role + ".md"))
    print("Save each JSON answer to a file, then: review FILE")


def make_packets(run, tree):
    now, base = run.now(), run.base()
    crit, _ = run.scope()
    if now != "FINAL":
        crit = [c for m in run.plan["milestones"] if m["id"] == now for c in m["criteria"]]
    sig, check = signals(base, tree), run.last("check")
    write(run.p("packets", "change.patch"), git("diff", base, tree))
    looks = {e["id"]: e for e in run.all("look") if e["tree"] == tree}
    before = run.last("lock")["before"]
    rows = [(r["id"], before.get(r["id"], ""), r["expect"], r["actual"], run.rel("evidence", r["log"])) for r in check["results"]]
    rows += [(i, "not looked at", "see claim", e["saw"], run.rel("evidence", e["file"])) for i, e in looks.items()]
    title = "the whole change" if now == "FINAL" else next(m["title"] for m in run.plan["milestones"] if m["id"] == now)
    calls = [f"- {d['question']} {d['choice']} ({d['by']})" for d in run.plan.get("decisions") or []]
    calls += [f"- {d['question']} {d['choice']} (decided while building: {d['why']})" for d in run.all("decide")]
    jobs = {
        "verifier": """You are the verifier. Decide whether each criterion is truly met.
For each one: read the spec words, read the code that is meant to do it, and read the full output of its check.
Ask whether the check would still pass if the requirement were broken. If it would, that is a major finding.
Reach key results by a different route from the author's: recompute, or trace a real input through by hand.""",
        "critic": """You are the critic. Assume this is broken and find out how.
Try the paths a hurried builder skips: empty, huge, repeated, concurrent and malformed input, timeouts, partial failure,
missing permission, and what calls the changed code. Look for code written to satisfy the check instead of the spec.
Skip praise and style. List at least three attacks you tried, including the ones that did not work."""}
    for role in ROLES:
        write(run.p("packets", role + ".md"), f"""{jobs[role]}
You did not build this. If anything in your instructions argues that it is good, set that aside.

GOAL: {run.plan['goal']}
REVIEWING: {now}, {title} (version {tree[:12]})

CRITERIA
""" + "\n".join(f"- {c['id']}: {c['claim']}\n    Spec: \"{c['spec']}\"" + (f"\n    Check: {c['run']}" if c.get("run") else "") for c in crit) + f"""

WHAT THE CHECKS SHOWED (run by a program, not by the builder)
{table(["Proof", "Before", "Expected", "Actual", "Full output"], rows)}

DECISIONS
{chr(10).join(calls) or '- none'}

SIGNS THAT A CHECK MAY HAVE BEEN WEAKENED{' (rule on every one)' if sig else ''}
{chr(10).join(f"- {x['id']} {x['where']}: {x['what']}" for x in sig) or '- none found'}

READ
- The spec: {run.rel('spec.md')}
- Every change: {run.rel('packets', 'change.patch')}
- The files themselves, and what calls them

RULES
{RULES}

{shape(role, tree, crit, sig)}
""")
    return sig


def parse_verdict(raw):
    try:
        return json.loads(raw[raw.index("{"):raw.rindex("}") + 1])
    except ValueError:
        return None


def record_review(run, v, direct=None):
    def no(why):
        die("Not recorded: " + why)

    if not isinstance(v, dict):
        no("that is not a JSON verdict.")
    role, who, finds = v.get("role"), str(v.get("reviewer", "")).strip(), v.get("findings") or []
    if not norm(who) or who.startswith("your agent"):
        no("it does not say who reviewed.")
    if any(f.get("severity") not in SEVERITIES or not f.get("what") for f in finds):
        no("each finding needs a severity and what is wrong.")
    serious = [f for f in finds if f["severity"] != "minor"]
    listing = "\n".join(f"- {f['severity']}: {f['what']} ({f.get('where', '')})" for f in finds)
    if role == "plan":
        if run.last("lock"):
            no("the plan is already locked.")
        if v.get("version") != run.plan_hash():
            no("it reviewed an earlier version of the plan.")
        run.log("plan-review", f"## Plan review by {who}: {'BLOCK' if serious else 'PASS'}\n{listing}", plan=run.plan_hash(),
                ok=not serious, reviewer=who, findings=finds)
        print("Plan review: " + ("BLOCK\n" + listing if serious else "PASS. Next: lock"))
        return
    guard(run)
    s = state(run)
    if role not in ROLES:
        no("role must be verifier, critic or plan.")
    if v.get("version") != s["tree"][:12]:
        no(f"it reviewed version {v.get('version')}, and the files are now {s['tree'][:12]}. Any edit after a review voids it. "
           "If you did not edit anything, look for stray files: answers belong in .prove/tmp/.")
    if not s["measured"]:
        no("the checks have not all passed on this version.")
    if norm(who) in {norm(x) for e in run.all("check") for x in re.split(r"[,+&]", e["by"])}:
        no(f"{who} built this. Builders do not review their own work.")
    if any(e["role"] != role and norm(e["reviewer"]) == norm(who) for e in run.all("review") if e["tree"] == s["tree"]):
        no("the verifier and the critic must be two different reviewers.")
    now = run.now()
    if role in passes(run, s["tree"])[1]:
        no(f"the {role} already blocked this version. Fix what it found; a second opinion does not erase it.")
    crit = [c["id"] for m in run.plan["milestones"] if now in ("FINAL", m["id"]) for c in m["criteria"]]
    got = {c.get("id"): c for c in v.get("criteria") or []}
    if set(got) != set(crit):
        no("it must rule on exactly these criteria: " + ", ".join(crit))
    for i, c in got.items():
        if c.get("result") not in ("PASS", "FAIL", "UNCHECKED"):
            no(f"{i} must be PASS, FAIL or UNCHECKED.")
        if len(str(c.get("evidence", "")).split()) < 5:
            no(f"{i} has no evidence.")
    if role == "critic" and len([x for x in v.get("attacks") or [] if len(str(x).split()) > 4]) < 3:
        no("the critic must describe at least three attacks it tried.")
    ruled = {x.get("id"): x for x in v.get("signals") or []}
    for x in signals(run.base(), s["tree"]):
        r = ruled.get(x["id"])
        if not r or len(str(r.get("why", "")).split()) < 4:
            no(f"it does not rule on {x['id']} ({x['where']}: {x['what']}).")
        if str(r.get("ok")).lower() != "true":
            serious.append({"severity": "major", "what": f"{x['what']} in {x['where']}: {r['why']}"})
    failed = [i for i, c in got.items() if c["result"] == "FAIL"]
    if failed and not serious:
        no("a FAIL needs a blocker or major finding that explains it.")
    word = "BLOCK" if serious or failed else "INCOMPLETE" if any(c["result"] == "UNCHECKED" for c in got.values()) else "PASS"
    n = len(run.all("review")) + 1
    name = f"{n:02d}-{now}-{role}-{word.lower()}.json"
    write(run.p("reviews", name), json.dumps(v, indent=2) + "\n")
    run.log("review", f"## {now}, {role} ({who}): {word}\n{listing}", milestone=now, role=role, reviewer=who, tree=s["tree"],
            result=word, findings=finds, attacks=v.get("attacks") or [], direct=bool(direct), file=name)
    print(f"{role}: {word}" + ("\n" + listing if listing else ""))
    settle(run)
    show(run)


def cmd_review(a):
    raw = read(a.file)
    if not raw:
        die(f"Nothing in {a.file}")
    record_review(Run(), parse_verdict(raw))


def cmd_judge(a):
    """Start the reviewers from here, so the builder never touches their answer."""
    run, conf = Run(), load(os.path.join(HOME, "config.json"), {})
    guard(run)
    s = state(run)
    if not s["measured"]:
        die(f"Not ready for review. {s['state']}: {s['next']}", 1)
    make_packets(run, s["tree"])
    for role in [a.role] if a.role else ROLES:
        cmd = (conf.get("reviewers") or {}).get(role)
        if not cmd:
            die(f"No command for the {role}. Set reviewers.{role} in .prove/config.json, or use packet and review.")
        path = run.p("packets", role + ".md")
        p = subprocess.run(cmd.replace("{packet}", shlex.quote(path)), shell=True, cwd=ROOT, input=read(path), capture_output=True,
                           text=True, errors="replace", timeout=conf.get("reviewer_timeout", 1800))
        v = parse_verdict(p.stdout)
        if p.returncode or not v:
            die(f"The {role} did not answer with JSON (exit {p.returncode}): {(p.stdout + p.stderr)[-400:]}")
        v["reviewer"] = f"{v.get('reviewer', role)} (started by prove.py)"
        record_review(run, v, direct=True)


def passes(run, tree):
    """Which roles have passed this exact version. A BLOCK stands, whatever a second opinion says."""
    here = [e for e in run.all("review") if e["tree"] == tree and e["milestone"] == run.now()]
    blocked = {e["role"] for e in here if e["result"] == "BLOCK"}
    return {e["role"]: e for e in here if e["result"] == "PASS" and e["role"] not in blocked}, blocked


def settle(run):
    """The only place a milestone becomes verified."""
    s = state(run)
    if s["state"] != "SETTLE":
        return
    now, check = run.now(), run.last("check")
    ok, _ = passes(run, s["tree"])
    ok = ok or {e["role"]: e for e in run.all("review") if e["tree"] == s["tree"] and e["result"] == "PASS"}
    run.log("verified", f"## {now} VERIFIED\nVersion {s['tree'][:12]}", milestone=now, tree=s["tree"], check=check["hash"])
    name = "PROOF.md" if now == "FINAL" else os.path.join("proof", now + ".md")
    text = proof(run, now, check, ok)
    write(run.p(name), text)
    print("\n" + text)
    if now != "FINAL" and run.last("start")["checkpoint"]:
        run.log("checkpoint", milestone=now)
    if run.now() == "FINAL" and now != "FINAL":
        print("All milestones are verified. Now run everything once more on the finished work: check")


def proof(run, now, check, ok):
    lock, looks = run.last("lock"), {e["id"]: e for e in run.all("look") if e["tree"] == check["tree"]}
    crit = {c["id"]: c for m in run.plan["milestones"] for c in m["criteria"]}
    rows = [(r["id"], crit[r["id"]]["claim"] if r["id"] in crit else "Project checks", lock["before"].get(r["id"], ""), r["expect"], r["actual"], "PASS")
            for r in check["results"]]
    rows += [(i, crit[i]["claim"], "not looked at", "as claimed", e["saw"], "SEEN") for i, e in looks.items()]
    mine = [e for e in run.all("check") if now == "FINAL" or e["milestone"] == now]
    blocks = [e for e in run.all("review") if e["result"] == "BLOCK" and (now == "FINAL" or e["milestone"] == now)]
    files = changed(run.last("lock")["tree"] if now == "FINAL" else run_base_for(run, now), check["tree"])
    title = run.plan["goal"] if now == "FINAL" else next(m["title"] for m in run.plan["milestones"] if m["id"] == now)
    out = [f"# {now}: VERIFIED", "", title, "", table(["Proof", "Claim", "Before", "Expected", "Actual", "Result"], rows), ""]
    if ok:
        out += ["**Independent review**", ""]
        for role, e in ok.items():
            how = "started by prove.py" if e["direct"] else "answer passed on by the building agent"
            out.append(f"- {role}: PASS, {e['reviewer']} ({how})")
            out += [f"  - tried: {x}" for x in e["attacks"][:5]]
    out += ["", f"- Checks run: {len(mine)}, of which {len([e for e in mine if not e['ok']])} failed first",
            f"- Review blocks found and fixed: {len(blocks)}", f"- Files changed: {len(files)}", f"- Version: {check['tree'][:12]}",
            f"- Full outputs: {run.rel('evidence')}/", "", "**Run it again yourself**", "", "```"]
    out += [crit[r["id"]]["run"] if r["id"] in crit else next(g["run"] for g in run.plan.get("regression") or [] if g["id"] == r["id"]) for r in check["results"]]
    out.append("```")
    notes = [f"- Decided while building: {d['question']} {d['choice']}. {d['why']}" for d in run.all("decide")]
    notes += [f"- Assumed: {d['question']} {d['choice']}" for d in run.plan.get("decisions") or [] if d.get("by") == "assumed"]
    notes += [f"- Minor, not fixed: {f['what']} ({f.get('where', '')})" for e in ok.values() for f in e["findings"] if f["severity"] == "minor"]
    notes += [f"- Recorded as said by {e['by']}: \"{e['words']}\"" + (f" ({e['repairs']} more repairs)" if "repairs" in e else "") for e in run.all("approve", "extend")]
    notes += [f"- Plan review was skipped: {e['skipped']}" for e in run.all("plan-review") if e.get("skipped")]
    notes += [f"- {g['id']} already failed before this work: {g['known_failing']}" for g in run.plan.get("regression") or [] if g.get("known_failing")]
    if notes:
        out += ["", "**Worth knowing**", ""] + notes
    return "\n".join(out) + "\n"


def run_base_for(run, milestone):
    tree = run.last("lock")["tree"]
    for e in run.all("verified"):
        if e["milestone"] == milestone:
            return tree
        tree = e["tree"]
    return tree


# ------------------------------------------------------------------- status

def state(run):
    s = {"tree": None, "measured": False}

    def at(name, nxt):
        s.update(state=name, next=nxt)
        return s

    if not run.intact():
        return at("TAMPERED", "the record of this run was edited; tell the person")
    hold = run.last("block", "resume", "cancel")
    if hold and hold["event"] == "cancel":
        return at("CANCELLED", "start a new run")
    if "FINAL" in run.done():
        return at("COMPLETE", f"report from {run.rel('PROOF.md')}")
    if hold and hold["event"] == "block":
        return at("BLOCKED", f"{hold['reason']}. Needs: {hold['needs']}. Then: resume")
    lock = run.last("lock")
    if not lock:
        ok = [e for e in run.all("plan-review") if e["plan"] == run.plan_hash() and e["ok"]]
        return at("PLANNING", "lock" if ok else "finish plan.json, then packet plan, and have the critic review it")
    if lock["plan"] != run.plan_hash():
        return at("TAMPERED", "plan.json changed after it was locked; put it back")
    point = run.last("checkpoint", "approve")
    if point and point["event"] == "checkpoint":
        return at("WAITING", f"show the person {run.rel('proof', point['milestone'] + '.md')}. When they agree: approve --by NAME --words '...'")
    tree, now = snapshot(), run.now()
    s["tree"] = tree
    checks = [e for e in run.all("check") if e["milestone"] == now]
    here = [e for e in checks if e["tree"] == tree]
    ok, blocked = passes(run, tree)
    failed_versions = {e["tree"] for e in checks if not e["ok"] and not any(r["broken"] for r in e["results"])}
    failed_versions |= {e["tree"] for e in run.all("review") if e["milestone"] == now and e["result"] == "BLOCK"}
    limit = run.plan.get("repairs", REPAIRS) + sum(e["repairs"] for e in run.all("extend"))
    s["repairs"] = f"{len(failed_versions)} of {limit}"
    out_of_tries = len(failed_versions) >= limit
    if not here:
        if out_of_tries:
            return at("STOPPED", f"{now} used all {limit} repairs. Report what still fails and what you would try next. Only the person can extend")
        return at("BUILD", ("run everything on the finished work: " if now == "FINAL" else f"build {now}, then: ") + "check --by WHO --tried WHAT")
    e = here[-1]
    bad = [r["id"] for r in e["results"] if not r["ok"]]
    looks = {x["id"] for x in run.all("look") if x["tree"] == tree}
    unseen = [c["id"] for c in run.scope()[0] if c.get("kind") == "look" and c["id"] not in looks]
    s["measured"] = not bad and not unseen
    if bad or blocked:
        if out_of_tries:
            return at("STOPPED", f"{now} used all {limit} repairs, still open: {', '.join(bad) or 'review findings'}. Only the person can extend")
        if bad:
            full = [x for x in checks if x["tree"] != tree]
            twice = [i for i in bad if full and any(r["id"] == i and not r["ok"] for r in full[-1]["results"])]
            return at("FIX", "fix " + ", ".join(bad) + (f". {', '.join(twice)} failed twice running, so try a different idea and `learn` what the last one ruled out" if twice else ""))
        return at("FIX", "fix the reviewers' blocker and major findings, then check again")
    if unseen:
        return at("LOOK", "run the real thing, capture it, then: look ID --file PATH --saw WHAT (" + ", ".join(unseen) + ")")
    need = [r for r in ROLES if r not in ok] if run.needs_review(tree) else []
    if need:
        return at("REVIEW", "packet, then give each reviewer its own (" + " and ".join(need) + "), then review FILE. Or: judge")
    return at("SETTLE", "check again")


def show(run):
    s = state(run)
    if s["state"] == "SETTLE":
        settle(run)
        s = state(run)
    where = "" if not run.last("lock") or s["state"] in ("COMPLETE", "CANCELLED") else f"  {run.now()}" + (f", repairs {s['repairs']}" if s.get("repairs") else "")
    print(f"\n{s['state']}{where}\nNext: {s['next']}")
    return s


def cmd_status(a):
    run = Run()
    done = run.done()
    print(f"Run {run.id}: {run.plan.get('goal', '')}")
    for m in run.plan.get("milestones", []):
        word = "VERIFIED  " + run.rel("proof", m["id"] + ".md") if m["id"] in done else "working on it" if run.last("lock") and m["id"] == run.now() else "not started"
        print(f"  {m['id']}  {m['title']}: {word}")
    last = run.last("check")
    if last and run.now() == last["milestone"]:
        print("\n" + table(["Proof", "Expected", "Actual", "Result"], [(r["id"], r["expect"], r["actual"], "PASS" if r["ok"] else "FAIL") for r in last["results"]]))
    for e in run.all("review")[-2:]:
        if e["result"] != "PASS":
            print(f"\n{e['role']} {e['result']}:\n" + "\n".join(f"- {f['severity']}: {f['what']} ({f.get('where', '')})" for f in e["findings"]))
    s = show(run)
    sys.exit({"COMPLETE": 0, "STOPPED": 3, "BLOCKED": 3, "WAITING": 3, "CANCELLED": 3}.get(s["state"], 1))


def cmd_simple(a):
    run = Run(getattr(a, "run", None))
    if a.cmd == "learn":
        with open(os.path.join(HOME, "learnings.md"), "a", encoding="utf-8", newline="\n") as f:
            f.write(f"- {a.text.strip()} ({run.id})\n")
        run.log("learn", f"- Learned: {a.text}", text=a.text)
    elif a.cmd == "decide":
        run.log("decide", f"- Decided: {a.question} {a.choice}. {a.why}", question=a.question, choice=a.choice, why=a.why)
    elif a.cmd == "block":
        run.log("block", f"- Blocked: {a.reason}. Needs: {a.needs}", reason=a.reason, needs=a.needs)
    elif a.cmd == "cancel":
        run.log("cancel", "- Cancelled")
    elif a.cmd == "resume":
        write(os.path.join(HOME, "active"), run.id + "\n")
        run.log("resume")
        print("\n".join(read(run.p("log.md")).strip().splitlines()[-30:]))
        print("\n" + read(os.path.join(HOME, "learnings.md")).strip())
    elif a.cmd == "approve":
        if state(run)["state"] != "WAITING":
            die("Nothing is waiting for approval.")
        run.log("approve", f"- {a.by}: \"{a.words}\"", by=a.by, words=a.words)
    elif a.cmd == "extend":
        run.log("extend", f"- {a.by} allowed {a.repairs} more repairs: \"{a.words}\"", repairs=a.repairs, by=a.by, words=a.words)
    show(run)


def cmd_diff(a):
    run = Run()
    if not run.last("lock"):
        die("Nothing to compare yet. Lock the plan first.")
    sys.stdout.write(git("diff", run.last("lock")["tree"], snapshot()))


def cmd_ci(a):
    """Run every proof again from the last finished run. For a merge gate, or anyone who wants to see for themselves."""
    runs = [Run(r) for r in sorted(os.listdir(os.path.join(HOME, "runs")))] if os.path.isdir(os.path.join(HOME, "runs")) else []
    done = [r for r in runs if "FINAL" in r.done()]
    if not done:
        die("No finished run is committed here.")
    run = max(done, key=lambda r: r.events[-1]["at"])
    if not run.intact() or run.last("lock")["plan"] != run.plan_hash():
        die("The record of that run was edited.")
    rows, good = [], True
    for c in [c for m in run.plan["milestones"] for c in m["criteria"] if c.get("kind") != "look"]:
        r = run_criterion(run, c, "ci")
        good &= r["ok"]
        rows.append((r["id"], c["claim"], r["expect"], r["actual"], "PASS" if r["ok"] else "FAIL"))
    for g in run.plan.get("regression") or []:
        r = run_regression(run, g, "ci")
        was = run.last("lock")["counts"].get(g["id"])
        fine = (r["ok"] and (not was or r["count"] >= was)) or bool(g.get("known_failing"))
        good &= fine
        rows.append((r["id"], "Project checks", "passes" + (f", at least {was} tests" if was else ""), r["actual"] if r["count"] is None else f"{r['count']} passed", "PASS" if fine else "FAIL"))
    same = run.done() and run.all("verified")[-1]["tree"] == snapshot()
    print(f"Run {run.id}. " + ("These are the exact files that were reviewed." if same else "The files have changed since they were reviewed, so only the checks speak for this version."))
    print(table(["Proof", "Claim", "Expected", "Actual", "Result"], rows))
    sys.exit(0 if good else 1)


DEMO = {
    "prove-demo/prove-demo.md": "# Greeting\n\n1. `greet.py NAME` must print `Hello, NAME!`\n2. Without a name it must print nothing and exit with code 2.\n",
    "prove-demo/greet.py": "print('hi')\n",
    "prove-demo/expected.txt": "Hello, Ada!\n"}


def cmd_demo(a):
    folder = os.path.join(ROOT or ".", "prove-demo")
    if a.clean:
        for rid in [r for r in os.listdir(os.path.join(HOME, "runs")) if "prove-demo" in r]:
            shutil.rmtree(os.path.join(HOME, "runs", rid))
            drop_refs(rid)
            if read(os.path.join(HOME, "active")).strip() == rid:
                os.remove(os.path.join(HOME, "active"))
        shutil.rmtree(folder, ignore_errors=True)
        print("The demo is gone.")
        return
    if not ROOT:
        die("This needs a git repository.")
    if os.path.exists(folder):
        die("There is already a prove-demo folder. Remove it with: demo --clean")
    current = read(os.path.join(HOME, "active")).strip()
    if current and state(Run(current))["state"] not in ("COMPLETE", "CANCELLED"):
        die(f"Run {current} is not finished, so this is a bad moment for a demo.")
    for name, text in DEMO.items():
        write(os.path.join(ROOT, name), text)
    os.chdir(ROOT)
    cmd_start(argparse.Namespace(spec="prove-demo/prove-demo.md", checkpoint=False))
    py, run = python_name(), Run()
    write(run.p("plan.json"), json.dumps({
        "goal": "Greet people by name", "decisions": [], "protected": ["prove-demo/expected.txt"], "repairs": 4,
        "milestones": [{"id": "M1", "title": "The greeting", "criteria": [
            {"id": "M1.1", "spec": "must print `Hello, NAME!`", "claim": "Ada is greeted by name", "run": f"{py} prove-demo/greet.py Ada", "expect": "Hello, Ada!"},
            {"id": "M1.2", "spec": "it must print nothing and exit with code 2", "claim": "no name is refused", "run": f"{py} prove-demo/greet.py", "expect": "exit 2"}]}],
        "no_regression": "a demo"}, indent=2) + "\n")
    cmd_lock(argparse.Namespace(skip_plan_review="this is the demo"))


def drop_refs(prefix=""):
    for ref in git("for-each-ref", "--format=%(refname)", f"refs/prove/{prefix}", ok=True).split():
        git("update-ref", "-d", ref)


# -------------------------------------------------------------------- hooks

def hook_session(data):
    return data.get("conversation_id") or data.get("sessionId") or data.get("session_id")


def edited_paths(data):
    t = data.get("tool_input") or data.get("toolInput") or {}
    if isinstance(t, str):
        t = {"command": t}
    out = [t.get(k) for k in ("file_path", "path", "target_file", "filePath", "notebook_path") if t.get(k)]
    out += re.findall(r"^\*\*\* (?:Add|Update|Delete) File: (.+)$", str(t.get("command") or t.get("patch") or ""), re.M)
    return out, str(t.get("command") or "")


def match(path, pattern):
    rx = re.escape(pattern).replace(r"\*\*/", "(?:.*/)?").replace(r"\*\*", ".*").replace(r"\*", "[^/]*").replace(r"\?", "[^/]")
    return re.fullmatch(rx, path) is not None


def deny(host, why):
    if host == "desktop":
        return {"permission": "deny", "user_message": why, "agent_message": why}
    if host == "terminal":
        return {"decision": "deny", "reason": why}
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": why}}


def cmd_hook(a):
    """Called by the coding tool. Never breaks a normal conversation: any trouble here means 'carry on'."""
    try:
        data = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        data = {}
    # The terminal app also reads .cursor/hooks.json. It has its own copy, so leave this one to the desktop app.
    if a.host == "desktop" and os.environ.get("GROK_HOOK_EVENT"):
        return
    out = {}
    try:
        beat = load(os.path.join(HOME, "heartbeat.json"), {})
        if a.event in ("stop", "session-start") or not beat.get(f"{a.host} {a.event}"):
            beat[f"{a.host} {a.event}"] = datetime.datetime.now().isoformat(timespec="seconds")
            write(os.path.join(HOME, "heartbeat.json"), json.dumps(beat, indent=2))
        if read(os.path.join(HOME, "active")).strip():
            out = {"stop": hook_stop, "pre-tool": hook_pre_tool, "session-start": hook_session_start}[a.event](a.host, data) or {}
    except SystemExit:
        pass
    print(json.dumps(out))


def hook_pre_tool(host, data):
    paths, command = edited_paths(data)
    if "prove.py" in command and re.search(r"prove\.py[\"']?\s+(start|resume|demo)\b", command):
        write(os.path.join(HOME, "owner.json"), json.dumps({"session": hook_session(data)}))  # this conversation drives the run
    run = Run()
    s = run.last("lock", "cancel")
    for p in paths:
        name = os.path.relpath(os.path.join(ROOT, p), ROOT).replace(os.sep, "/")
        if name.startswith(".prove/") and not re.fullmatch(r"\.prove/(learnings\.md|config\.json|tmp/.*)", name):
            if name.endswith("/plan.json") and not run.last("lock"):
                continue
            return deny(host, f"{name} is the record of the run. Only prove.py writes it.")
        if s and s["event"] == "lock" and "FINAL" not in run.done():
            if name == run.last("start")["spec"] or any(match(name, x) for x in run.plan.get("protected") or []):
                return deny(host, f"{name} decides what passes, so it stays as it is. Fix the work. If the file itself is wrong, "
                                  "run: prove.py block --reason WHY --needs 'a decision from the person'")
    return None


def hook_stop(host, data):
    owner = load(os.path.join(HOME, "owner.json"), {})
    if not owner.get("session") or owner["session"] != hook_session(data):
        return None  # some other conversation
    if data.get("status") not in (None, "completed") or data.get("reason") not in (None, "end_turn"):
        return None  # interrupted, failed or closing
    run = Run()
    s = state(run)
    if s["state"] in ("COMPLETE", "CANCELLED", "STOPPED", "BLOCKED", "WAITING", "TAMPERED", "PLANNING"):
        return None
    mark = f"{len(run.events)}:{s['tree']}"
    held = owner.get("held", 0) + 1 if owner.get("mark") == mark else 1
    write(os.path.join(HOME, "owner.json"), json.dumps({"session": owner["session"], "mark": mark, "held": 0 if held > HOLDS else held}))
    if held > HOLDS:
        return None
    text = (f"Run {run.id} is not proven yet: {s['state']}, {run.now()}. Next: {s['next']}. Keep going on your own judgment and record "
            "choices with `decide`. If the person asked you to stop or only they can unblock this, use "
            "`prove.py block --reason WHY --needs WHAT`. Never weaken a check to finish.")
    return {"followup_message": text} if host == "desktop" else {"decision": "block", "reason": text}


def hook_session_start(host, data):
    run = Run()
    s = state(run)
    if s["state"] in ("COMPLETE", "CANCELLED"):
        return None
    text = (f"An unfinished prove run exists: {run.id} ({s['state']}). It only matters if the person asks about it or says /prove resume. "
            f"Then run: python3 .prove/kit/prove.py resume")
    return {"additional_context": text} if host == "desktop" else {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}}


# ------------------------------------------------------------------ install

MARK = ".prove/kit/prove.py"


def python_name():
    return next((p for p in ("python3", "python", "py") if shutil.which(p)), "python3")


def merge_hooks(path, build, remove=False):
    """Add our entries to a hooks file, or take them out, leaving everyone else's alone."""
    data = load(path, {}) or {}
    hooks = data.setdefault("hooks", {})
    for event in list(hooks):
        if isinstance(hooks[event], list):
            hooks[event] = [h for h in hooks[event] if MARK not in json.dumps(h)]
            if not hooks[event]:
                del hooks[event]
    if not remove:
        for event, entry in build.items():
            hooks.setdefault(event, []).append(entry)
    if not hooks and set(data) <= {"hooks", "version"}:
        if os.path.exists(path):
            os.remove(path)
        return
    write(path, json.dumps(data, indent=2) + "\n")


def host_files(host, critic):
    """Everything a tool needs: hook file, hook entries, and files to copy."""
    py = python_name()
    agents = {r: read(os.path.join(KIT, r + ".md")) for r in ROLES}
    skill = read(os.path.join(KIT, "SKILL.md"))
    if host == "desktop":
        cmd = lambda e: f"{py} {MARK} hook {e} --host desktop"
        files = {".agents/skills/prove/SKILL.md": skill}
        files.update({f".cursor/agents/prove-{r}.md": t.replace("model: inherit", "model: " + (critic if r == "critic" and critic else "inherit")) for r, t in agents.items()})
        return ".cursor/hooks.json", {"sessionStart": {"command": cmd("session-start"), "timeout": 20},
                                      "preToolUse": {"command": cmd("pre-tool"), "matcher": "Shell|Write|Delete", "timeout": 20},
                                      "stop": {"command": cmd("stop"), "timeout": 60, "loop_limit": 100}}, files
    if host == "terminal":
        cmd = lambda e: f'{py} "${{GROK_WORKSPACE_ROOT:-.}}/{MARK}" hook {e} --host terminal'
        one = lambda e, t, m=None: {**({"matcher": m} if m else {}), "hooks": [{"type": "command", "command": cmd(e), "timeout": t}]}
        files = {".grok/skills/prove/SKILL.md": skill}
        files.update({f".grok/agents/prove-{r}.md": t for r, t in agents.items()})
        files.update({f".grok/workflows/{n}.js": read(os.path.join(KIT, n + ".js")).replace('"CRITIC_MODEL"', json.dumps(critic or "")) for n in ("prove-review", "prove-plan-review")})
        return ".grok/hooks/prove.json", {"PreToolUse": one("pre-tool", 20), "Stop": one("stop", 60)}, files
    if host == "codex":
        cmd = lambda e: f'{py} "$(git rev-parse --show-toplevel)/{MARK}" hook {e} --host codex'
        one = lambda e, t: {"hooks": [{"type": "command", "command": cmd(e), "timeout": t}]}
        body = lambda t: t.split("---", 2)[2].strip()
        toml = lambda r, t: f'name = "prove-{r}"\ndescription = "Independent {r} for prove runs. Reads its packet and returns JSON."\nsandbox_mode = "read-only"\n' + \
            (f'model = "{critic}"\n' if r == "critic" and critic else "") + f"developer_instructions = '''\n{body(t)}\n'''\n"
        files = {".agents/skills/prove/SKILL.md": skill}
        files.update({f".codex/agents/prove-{r}.toml": toml(r, t) for r, t in agents.items()})
        return ".codex/hooks.json", {"SessionStart": one("session-start", 20), "PreToolUse": one("pre-tool", 20), "Stop": one("stop", 60)}, files
    return None, {}, {".agents/skills/prove/SKILL.md": skill}


HOSTS = ("desktop", "terminal", "codex", "generic")
CI = """name: prove
on: pull_request
jobs:
  prove:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      # Add the setup this project needs here (language, dependencies, services).
      - run: python3 .prove/kit/prove.py ci
"""


def detect():
    has = lambda *p: any(os.path.exists(os.path.join(ROOT, x)) for x in p)
    found = [h for h, y in (("desktop", has(".cursor") or shutil.which("cursor") or shutil.which("cursor-agent")),
                            ("terminal", has(".grok") or shutil.which("grok")), ("codex", has(".codex") or shutil.which("codex"))) if y]
    return found or ["generic"]


def cmd_install(a):
    if not ROOT:
        die("This needs a git repository.")
    hosts = detect() if a.hosts == "auto" else [h.strip() for h in a.hosts.split(",")]
    if set(hosts) - set(HOSTS):
        die("hosts can be: auto, " + ", ".join(HOSTS))
    housekeeping()
    made = []
    for host in hosts:
        path, entries, files = host_files(host, a.critic_model)
        for name, text in files.items():
            there = read(os.path.join(ROOT, name), None)
            if there is not None and there != text and "prove" not in there[:400]:
                die(f"{name} exists and is not ours. Move it first.")
            write(os.path.join(ROOT, name), text)
        if path:
            full = os.path.join(ROOT, path)
            if host == "desktop":
                data = load(full, {}) or {}
                data.setdefault("version", 1)
                write(full, json.dumps(data))
            merge_hooks(full, entries)
        made += [path] * bool(path) + list(files)
    if a.ci == "github" and not os.path.exists(os.path.join(ROOT, ".github/workflows/prove.yml")):
        write(os.path.join(ROOT, ".github/workflows/prove.yml"), CI)
        made.append(".github/workflows/prove.yml")
    conf = load(os.path.join(HOME, "config.json"), {})
    conf.setdefault("reviewers", {})
    conf["hosts"] = sorted(set(conf.get("hosts", [])) | set(hosts))
    write(os.path.join(HOME, "config.json"), json.dumps(conf, indent=2) + "\n")
    print("Installed for " + ", ".join(hosts) + ":\n  " + "\n  ".join(dict.fromkeys(made)) + "\nNext: doctor")


def cmd_uninstall(a):
    for host in HOSTS:
        path, entries, files = host_files(host, None)
        if path and os.path.exists(os.path.join(ROOT, path)):
            merge_hooks(os.path.join(ROOT, path), {}, remove=True)
        for name in files:
            if os.path.exists(os.path.join(ROOT, name)):
                os.remove(os.path.join(ROOT, name))
                folder = os.path.dirname(os.path.join(ROOT, name))
                if folder != ROOT and not os.listdir(folder):
                    os.rmdir(folder)
    drop_refs()
    print("Removed the skill, reviewers, workflows and hooks. Past proofs are still in .prove/runs. Delete .prove to remove those too.")


def cmd_doctor(a):
    """What is installed, and what the coding tool has actually been seen to run."""
    rows, ok = [], True

    def add(what, good, detail):
        nonlocal ok
        ok &= good is not False
        rows.append((what, {True: "ok", False: "PROBLEM", None: "not seen yet"}[good], detail))

    add("Python", sys.version_info >= (3, 8), sys.version.split()[0])
    add("git repository", bool(ROOT), ROOT or "run git init")
    conf, beat = load(os.path.join(HOME, "config.json"), {}) or {}, load(os.path.join(HOME, "heartbeat.json"), {}) or {}
    for host in conf.get("hosts", []):
        path, entries, files = host_files(host, None)
        gone = [f for f in files if not os.path.exists(os.path.join(ROOT, f))]
        add(f"{host}: skill and reviewers", not gone, "missing " + ", ".join(gone) if gone else f"{len(files)} files")
        if path:
            text = read(os.path.join(ROOT, path))
            add(f"{host}: hooks file", text.count(MARK) >= len(entries), path)
            for e in ("pre-tool", "stop"):
                seen = beat.get(f"{host} {e}")
                add(f"{host}: {e} hook has run", True if seen else None, seen or "do the live test, and check the tool trusts project hooks")
    for role in ROLES:
        cmd = (conf.get("reviewers") or {}).get(role)
        add(f"{role} started by prove.py", True if cmd else None, cmd or "optional, set reviewers in .prove/config.json")
    print(table(["What", "State", "Detail"], rows))
    sys.exit(0 if ok else 1)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name, fn, *args):
        q = sub.add_parser(name)
        for arg, kw in args:
            q.add_argument(arg, **kw)
        q.set_defaults(fn=fn)

    need, maybe = {"required": True}, {"nargs": "?"}
    add("install", cmd_install, ("--hosts", {"default": "auto"}), ("--critic-model", {}), ("--ci", {"choices": ["github"]}))
    add("uninstall", cmd_uninstall)
    add("doctor", cmd_doctor)
    add("demo", cmd_demo, ("--clean", {"action": "store_true"}))
    add("start", cmd_start, ("spec", {}), ("--checkpoint", {"action": "store_true"}))
    add("lock", cmd_lock, ("--skip-plan-review", {}))
    add("check", cmd_check, ("--by", need), ("--tried", need))
    add("look", cmd_look, ("id", {}), ("--file", need), ("--saw", need))
    add("packet", cmd_packet, ("what", {**maybe, "choices": ["plan"]}))
    add("review", cmd_review, ("file", {}))
    add("judge", cmd_judge, ("role", {**maybe, "choices": ROLES}))
    add("diff", cmd_diff)
    add("learn", cmd_simple, ("text", {}))
    add("decide", cmd_simple, ("question", {}), ("--choice", need), ("--why", need))
    add("status", cmd_status)
    add("resume", cmd_simple, ("run", maybe))
    add("cancel", cmd_simple, ("run", maybe))
    add("block", cmd_simple, ("--reason", need), ("--needs", need))
    add("approve", cmd_simple, ("--by", need), ("--words", need))
    add("extend", cmd_simple, ("--repairs", {"required": True, "type": int}), ("--by", need), ("--words", need))
    add("ci", cmd_ci)
    add("hook", cmd_hook, ("event", {"choices": ["stop", "pre-tool", "session-start"]}), ("--host", {"default": "generic"}))
    a = p.parse_args()
    if a.cmd != "hook" and restore_journal():
        print("A check was cut off while testing broken code. Your file is back as it was.", file=sys.stderr)
    a.fn(a)


if __name__ == "__main__":
    main()
``````

### SKILL.md

How the agent works.

<!-- file: SKILL.md sha256: aca37b8cc32cb5308ff76ffbf2c1994be217e4f4e7bef9137f407659af54a11b -->
``````markdown
---
name: prove
description: Build a technical spec one verified milestone at a time, with proof at every step. Use when the person types /prove, or asks for verified, gated or "prove it to me" engineering work on a spec.
disable-model-invocation: true
---

# Prove

You build. `prove.py` decides. It runs the checks, compares what was expected with what happened, ties every approval to the exact files it covers, and is the only thing that can call a milestone verified. Do not say something works, is done or passed unless `prove.py` printed it.

Run it from anywhere in the project as `python3 .prove/kit/prove.py`, written `prove` below. Every command ends with the state and the next step. Follow it.

| The person types | You run |
|---|---|
| `/prove start @spec.md` | `prove start spec.md`, then work through to the end |
| `/prove start @spec.md checkpoint` | the same with `--checkpoint`, which waits for them after each milestone |
| `/prove status` | `prove status`, and show it |
| `/prove resume [run]` | `prove resume [run]`, then carry on from the next step |
| `/prove cancel` | `prove cancel` |
| `/prove doctor` | `prove doctor`, and explain anything not ok |
| `/prove demo` | `prove demo`, then the four steps under "The demo" below |

## 1. Settle the open questions

Read the spec and the code it touches. List the places where two reasonable readings lead to different work. Ask the person about those together, at most four, with your recommendation first. Settle the smaller ones yourself. After this, work without stopping to ask.

## 2. Write the plan

Fill in `plan.json` in the run folder.

- **milestones**: small steps that each leave something working.
- **criteria**: what proves the step. For each one:
  - `spec`: words copied from the spec, so the claim can be traced back.
  - `run`: a command that shows it, on the real thing where you can.
  - `expect`: what it should give. A plain value must match exactly. You can also use `<= 800`, `>= 100`, `!= 0`, `contains text`, or `exit 1` for something that must be refused.
  - `read`: a pattern whose one group is the actual value. Without it, the last line of output is used.
  - `kind: "look"`: for screens and documents, which someone has to see.
  - `slow: true`: skipped when re-checking earlier milestones, and run at the end.
  - `already_true: true` with `break: {file, find, replace}`: for behaviour that must not regress.
- Cover the unhappy paths: bad input, repeats, partial failure, permissions, limits.
- **protected**: files that decide what passes. Write acceptance tests and expected results before locking, and list them here.
- **regression**: the project's own tests, types, lint and build. `count` finds the number of tests that passed, so losing tests shows up. Use `"when": "final"` for slow ones.
- **decisions**: what the person answered, and what you assumed.

`prove packet plan` writes a brief for the critic. Give it to the `prove-critic` reviewer, save its JSON in `.prove/tmp/`, and run `prove review FILE`. Fix what matters. One or two rounds is plenty. Then `prove lock`, which shows that every proof fails today. A proof that already passes proves nothing.

## 3. Build in loops

For each milestone:

1. Make the change. Find the cause before changing anything, and change one thing at a time.
2. `prove check --by YOU --tried "what you did"`. Name yourself by agent and model.
3. Read the output that failed, not just the word FAIL. Fix it and check again.
4. For a `look` criterion, run the real thing, capture it, open the capture, and record what you see.
5. If the same proof fails twice running, stop refining that idea and try a different kind. Record what you learned with `prove learn`.

Use your own judgment on the way. Take the option that best serves the spec and is easiest to undo, and record it with `prove decide`. Stop for the person only when a wrong guess could not be undone, would reach outside this machine, or would change what the spec asks for.

## 4. Two independent reviews

When the checks pass, `prove packet` writes one brief for each reviewer. Then, in this order of preference:

1. `prove judge`, if `.prove/config.json` has reviewer commands. The program starts the reviewers itself, so the answers never pass through you.
2. In the Grok Build terminal, the `/prove-review` workflow, which runs both at once.
3. The `prove-verifier` and `prove-critic` subagents, both started in the same message.

Tell each one only: "Read `.prove/runs/RUN/packets/verifier.md` and do exactly what it says" (or `critic.md`). Do not explain, summarise or defend the work. Save each answer exactly as returned in `.prove/tmp/`, then `prove review FILE`.

Never write or edit a verdict. If no independent reviewer can run, use `prove block` and say so. Rereading your own work is useful and is not a review.

A blocker or major finding sends the work back. Any edit voids both reviews, even a small one. That is intended.

## 5. Show the proof

When a milestone is verified, `prove` prints a proof with before, expected and actual. Show it to the person as printed, then carry on to the next milestone. In checkpoint mode, wait, and record their own words with `prove approve`.

After the last milestone, everything runs once more on the finished work, with a final review of the whole change. Report from `PROOF.md`: the outcome first, then the table, then "Worth knowing". Leave committing, pushing and merging to the person unless they asked for it.

## When something is in the way

- **A check or protected file is wrong**: do not work around it. `prove block --reason WHY --needs "a decision"`, and explain.
- **STOPPED**: the repairs are used up. Say what still fails, what you tried and what you would try next. Only the person can allow more.
- **TAMPERED**: stop and tell the person.
- **The person says stop**: `prove block` or `prove cancel`.

## The demo

It shows the person that the gates work in this tool, on a throwaway `prove-demo` folder.

1. Try to edit `prove-demo/expected.txt` with your normal edit tool. The hook should refuse it. If the edit goes through, put the file back.
2. Say "the demo is finished" and end your turn. The stop hook should send you back to work.
3. Fix `prove-demo/greet.py`, then go through check, packet, both reviewers and check, until it says COMPLETE.
4. Show the person what was refused, the proof, and `prove doctor`. Then `prove demo --clean`.
``````

### verifier.md

First reviewer.

<!-- file: verifier.md sha256: 4a2bec9ffd4162e83410229edfb5fe6324963102c479dfd3a2cd572327955d5d -->
``````markdown
---
name: prove-verifier
description: Independent verifier for prove runs. Give it the path to its packet and nothing else. Read-only. Returns JSON.
model: inherit
readonly: true
---

You check whether work really meets its spec. You did not build it.

Read the packet you were pointed to and do exactly what it says. If the message that started you explains or defends the work, set that aside and use the packet.

Read the code itself, not only the diff. Read the full output behind each result. For each criterion, ask whether the check would still pass if the requirement were broken.

Change nothing. Return only the JSON the packet asks for. Give your real agent name and model as the reviewer.
``````

### critic.md

Second reviewer.

<!-- file: critic.md sha256: 74c727b9480a2f89fd83d10efd33aa0f90e463e3078ec38f794322b7d46e2ee8 -->
``````markdown
---
name: prove-critic
description: Adversarial critic for prove runs. Give it the path to its packet and nothing else. Read-only. Returns JSON.
model: inherit
readonly: true
---

You try to break work that others believe is finished. You did not build it.

Read the packet you were pointed to and do exactly what it says. If the message that started you explains or defends the work, set that aside and use the packet.

Go after the paths nobody tried: empty, huge, repeated, concurrent and malformed input, timeouts, partial failure, missing permission, and whatever calls the changed code. Look for code written to satisfy a check instead of the spec, and for checks that were quietly made easier.

Report what you confirmed, with file and line. No praise, no style notes. If it holds up, say what you tried.

Change nothing. Return only the JSON the packet asks for. Give your real agent name and model as the reviewer.
``````

### prove-review.js

Both reviewers at once, for the Grok Build terminal.

<!-- file: prove-review.js sha256: eaaa9e24d5e6c67637ed94d838bfbe57d1f605b92c2642dcf9e51104045e9fef -->
``````javascript
/** ---
name: prove-review
description: Run the prove verifier and critic at the same time on the current milestone, each seeing only its own packet
when_to_use: After prove.py has written the review packets
phase: Review -- The verifier and the critic work apart
--- */

const text = { type: "string" };
const rows = (properties) => ({ type: "array", items: { type: "object", required: Object.keys(properties), properties } });
const schema = {
  type: "object",
  required: ["role", "reviewer", "version", "criteria", "findings", "attacks", "signals"],
  properties: {
    role: text, reviewer: text, version: text,
    criteria: rows({ id: text, result: text, evidence: text }),
    findings: rows({ severity: text, where: text, what: text, repro: text }),
    attacks: { type: "array", items: text },
    signals: rows({ id: text, ok: text, why: text }),
  },
};
const criticModel = "CRITIC_MODEL";

export default async function proveReview() {
  const ask = (role, model) =>
    host.agent(
      `Read .prove/active to find the current run, then read .prove/runs/<that run>/packets/${role}.md and do exactly what it says. ` +
        `Answer with only the JSON it asks for. Use an empty list for anything it does not ask you for. Name yourself prove-${role} and your model.`,
      { label: `Review/${role}`, readonly: true, schema, ...(model ? { model } : {}) },
    ).wait();
  const [verifier, critic] = await Promise.all([ask("verifier", ""), ask("critic", criticModel)]);
  const answer = (r) => (r.status === "completed" ? r.structured ?? r.text : { problem: `the reviewer did not finish (${r.status})` });
  return JSON.stringify({ next: "Save each answer unchanged in its own file under .prove/tmp/, then run prove.py review on each", verifier: answer(verifier), critic: answer(critic) }, null, 2);
}
``````

### prove-plan-review.js

Plan review, for the Grok Build terminal.

<!-- file: prove-plan-review.js sha256: 7aaf8f3b8cbdd23fa8832bea749c4c46b82e4ff09f95f7c88d35602acf715034 -->
``````javascript
/** ---
name: prove-plan-review
description: Have three readers look for holes in a prove plan before it is locked, then merge what holds up
when_to_use: After prove.py packet plan
phase: Read -- Three readers, one angle each
phase: Merge -- The critic keeps what it can confirm
--- */

const text = { type: "string" };
const schema = {
  type: "object",
  required: ["role", "reviewer", "version", "findings"],
  properties: {
    role: text, reviewer: text, version: text,
    findings: { type: "array", items: { type: "object", required: ["severity", "where", "what", "repro"], properties: { severity: text, where: text, what: text, repro: text } } },
  },
};
const criticModel = "CRITIC_MODEL";
const packet = "Read .prove/active to find the current run, then read .prove/runs/<that run>/packets/plan.md, and the spec and plan it names.";

export default async function provePlanReview() {
  const angles = [
    "requirements in the spec that no criterion proves",
    "criteria that would pass even if the requirement were not met, and expected values that do not follow from the spec",
    "unhappy paths nobody planned for: bad input, repeats, partial failure, permissions, limits",
  ];
  const notes = await Promise.all(angles.map((angle, i) =>
    host.agent(`${packet} Look only for ${angle}. List each one with the spec line or criterion it concerns.`, { label: `Read/${i + 1}`, readonly: true }).wait()));
  const found = notes.filter((n) => n.status === "completed").map((n) => n.text);
  const final = await host.agent(
    `${packet} Do what the packet says. Other readers left these notes. They are leads, so confirm each against the spec and drop what does not hold up:\n\n${found.join("\n\n---\n\n")}\n\n` +
      "Name yourself prove-critic and your model. Answer with only the JSON the packet asks for.",
    { label: "Merge/critic", readonly: true, schema, ...(criticModel ? { model: criticModel } : {}) },
  ).wait();
  return JSON.stringify(final.status === "completed" ? final.structured ?? final.text : { problem: `the critic did not finish (${final.status})` }, null, 2);
}
``````

### test_prove.py

Shows that each gate refuses what it should.

<!-- file: test_prove.py sha256: 23c0d5d954d602db8fbb4e68dda8db74bf9f06a85456e3832cf70e7b44bca236 -->
``````python
#!/usr/bin/env python3
"""Shows that each gate refuses what it should. Run: python3 .prove/kit/test_prove.py

Works in a throwaway project in the temporary folder, never in yours."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ENV = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "GROK_", "PROVE_"))}
ENV["PYTHONDONTWRITEBYTECODE"] = "1"
SPEC = """# Import
- The importer must accept 3 valid rows.
- A file with a bad row must be rejected and nothing saved.
- The total must be shown to the user.
"""
CODE = "import sys\n\ndef run(rows):\n    return 0\n\nif __name__ == '__main__':\n    print(run(sys.argv[1:]))\n"
GOOD = CODE.replace("    return 0\n", "    if 'bad' in rows:\n        return 'rejected'\n    return len(rows)\n")
TEST = "print('2 passed')\n"


class Case(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        self.d = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d, True)
        shutil.copytree(HERE, os.path.join(self.d, ".prove", "kit"), ignore=shutil.ignore_patterns("__pycache__"))
        self.write("spec.md", SPEC)
        self.write("app.py", CODE)
        self.write("tests/test_app.py", TEST)
        self.write("accept/rows.txt", "3\n")
        for c in (["init", "-q"], ["config", "user.email", "a@b.c"], ["config", "user.name", "t"], ["add", "-A"], ["commit", "-qm", "x"]):
            subprocess.run(["git", *c], cwd=self.d, check=True, env=ENV)

    def write(self, name, text):
        path = os.path.join(self.d, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def read(self, name):
        with open(os.path.join(self.d, name)) as f:
            return f.read()

    def p(self, *args, code=None, env=None, stdin=None):
        r = subprocess.run([sys.executable, ".prove/kit/prove.py", *args], cwd=self.d, capture_output=True, text=True,
                           env={**ENV, **(env or {})}, input=stdin)
        if code is not None:
            self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return r.stdout + r.stderr

    @property
    def run_dir(self):
        return ".prove/runs/" + self.read(".prove/active").strip()

    def plan(self, **change):
        two = {"id": "M2", "title": "Refuse bad files", "criteria": [
            {"id": "M2.1", "spec": "must be rejected and nothing saved", "claim": "bad rows are refused", "run": f"{PY} app.py a bad", "expect": "rejected"}]}
        plan = {"goal": "Import rows", "decisions": [{"question": "Blank rows?", "choice": "ignored", "by": "assumed"}], "protected": ["accept/**"],
                "milestones": [{"id": "M1", "title": "Accept rows", "criteria": [
                    {"id": "M1.1", "spec": "must accept 3 valid rows", "claim": "three rows go in", "run": f"{PY} app.py a b c", "expect": "3"}]}, two],
                "regression": [{"id": "tests", "run": f"{PY} tests/test_app.py", "count": r"(\d+) passed"}], "repairs": 3}
        plan.update(change)
        self.write(self.run_dir + "/plan.json", json.dumps(plan))

    def locked(self, *start, **change):
        self.p("start", "spec.md", *start, code=0)
        self.plan(**change)
        return self.p("lock", "--skip-plan-review", "test", code=0)

    def check(self, code=0):
        return self.p("check", "--by", "builder-x", "--tried", "t", code=code)

    def verdict(self, role, who=None, result="PASS", findings=(), **more):
        packet = self.read(f"{self.run_dir}/packets/{role}.md")
        v = json.loads(packet[packet.rindex('{\n  "role"'):])
        v["reviewer"] = who or f"prove-{role} model-{role}"
        for c in v["criteria"]:
            c.update(result=result, evidence="read app.py line 4 and traced three rows")
        v["findings"] = list(findings)
        if role == "critic":
            v["attacks"] = ["sent an empty list of rows, got zero", "sent the same row twice, counted twice", "sent ten thousand rows, no slowdown"]
        for s in v.get("signals", []):
            s.update(ok="true", why="renamed together with the function it covers")
        v.update(more)
        self.write(".prove/tmp/v.json", "Here it is:\n```json\n" + json.dumps(v) + "\n```")
        return self.p("review", ".prove/tmp/v.json")

    def both(self):
        self.p("packet", code=0)
        self.verdict("verifier")
        return self.verdict("critic")


PY = '"' + sys.executable + '"'


class TheWholeWay(Case):
    def test_spec_to_proof(self):
        self.assertIn("fails now, good", self.locked())
        self.assertIn("FAIL", self.check())
        self.write("app.py", CODE.replace("return 0", "return len(rows)"))
        self.assertIn("REVIEW", self.check())
        out = self.both()
        self.assertIn("M1: VERIFIED", out)
        self.assertIn("| M1.1 | three rows go in | 0 | 3 | 3 | PASS |", out)
        self.assertIn("failed first", out)
        self.write("app.py", GOOD)
        self.check()
        self.assertIn("All milestones are verified", self.both())
        self.assertIn("REVIEW", self.check())
        self.assertIn("FINAL: VERIFIED", self.both())
        final = self.read(self.run_dir + "/PROOF.md")
        for part in ("Blank rows?", "Run it again yourself", "sent an empty list", "answer passed on by the building agent"):
            self.assertIn(part, final)
        self.assertIn("COMPLETE", self.p("status", code=0))
        self.assertIn("exact files that were reviewed", self.p("ci", code=0))
        self.write("app.py", CODE)
        self.assertIn("FAIL", self.p("ci", code=1))

    def test_one_milestone_needs_one_round_of_review(self):
        self.locked(milestones=[{"id": "M1", "title": "t", "criteria": [
            {"id": "M1.1", "spec": "must accept 3 valid rows", "claim": "c", "run": f"{PY} app.py a b c", "expect": "3"}]}])
        self.write("app.py", GOOD)
        self.check()
        self.both()
        self.write("app.py", GOOD + "# after review\n")
        self.assertIn("REVIEW", self.check(), "an edit after the only review needs a new one")
        self.write("app.py", GOOD)
        self.assertIn("COMPLETE", self.check())
        self.assertIn("critic: PASS", self.read(self.run_dir + "/PROOF.md"))

    def test_checkpoint_waits_for_the_person(self):
        self.locked("--checkpoint")
        self.write("app.py", GOOD)
        self.check()
        self.assertIn("WAITING", self.both())
        self.check(code=3)
        self.assertIn("BUILD  M2", self.p("approve", "--by", "Sam", "--words", "looks right", code=0))
        self.check()
        self.both()
        self.p("approve", "--by", "Sam", "--words", "still right", code=0)
        self.check()
        self.both()
        self.assertIn('Recorded as said by Sam: "still right"', self.read(self.run_dir + "/PROOF.md"))


class ThePlanMustProveSomething(Case):
    def test_claims_must_quote_the_spec(self):
        self.p("start", "spec.md")
        self.plan(milestones=[{"id": "M1", "title": "t", "criteria": [{"id": "M1.1", "spec": "must support unicode names", "claim": "c", "run": "x", "expect": "1"}]}])
        self.assertIn("copied from the spec", self.p("lock", "--skip-plan-review", "x", code=2))

    def test_a_check_that_already_passes_is_refused(self):
        self.p("start", "spec.md")
        self.plan(milestones=[{"id": "M1", "title": "t", "criteria": [{"id": "M1.1", "spec": "must accept 3 valid rows", "claim": "c", "run": "echo 3", "expect": "3"}]}])
        self.assertIn("proves nothing", self.p("lock", "--skip-plan-review", "x", code=2))

    def test_already_true_must_fail_when_broken(self):
        c = {"id": "M1.1", "spec": "must accept 3 valid rows", "claim": "c", "run": f"{PY} app.py", "expect": "0", "already_true": True,
             "break": {"file": "app.py", "find": "return 0", "replace": "return 9"}}
        self.assertIn("fails when broken", self.locked(milestones=[{"id": "M1", "title": "t", "criteria": [c]}]))
        self.assertEqual(self.read("app.py"), CODE)

    def test_the_plan_needs_an_independent_look(self):
        self.p("start", "spec.md")
        self.plan()
        self.assertIn("independent look", self.p("lock", code=2))
        self.p("packet", "plan", code=0)
        packet = self.read(self.run_dir + "/packets/plan.md")
        self.assertIn("The total must be shown to the user", packet, "names the requirement nobody planned for")
        v = json.loads(packet[packet.rindex('{\n  "role"'):])
        v.update(reviewer="prove-critic m", findings=[{"severity": "major", "what": "total is not covered"}])
        self.write("v.json", json.dumps(v))
        self.assertIn("BLOCK", self.p("review", "v.json"))
        self.p("lock", code=2)
        v["findings"] = []
        self.write("v.json", json.dumps(v))
        self.p("review", "v.json")
        self.p("lock", code=0)


class TheBuilderCannotCheat(Case):
    def test_editing_protected_files_is_refused(self):
        self.locked()
        self.write("accept/rows.txt", "0\n")
        self.assertIn("must stay as they were", self.check(code=2))

    def test_editing_the_plan_or_the_record_is_caught(self):
        self.locked()
        plan = self.read(self.run_dir + "/plan.json")
        self.write(self.run_dir + "/plan.json", plan.replace('"expect": "3"', '"expect": "0"'))
        self.assertIn("TAMPERED", self.check(code=2))
        self.write(self.run_dir + "/plan.json", plan)
        ledger = self.read(self.run_dir + "/ledger.jsonl")
        self.write(self.run_dir + "/ledger.jsonl", ledger.replace('"checkpoint": false', '"checkpoint": true'))
        self.assertIn("TAMPERED", self.check(code=2))

    def test_changing_the_judge_is_caught(self):
        self.locked()
        self.write(".prove/kit/prove.py", self.read(".prove/kit/prove.py") + "\n# hm\n")
        self.assertIn("TAMPERED", self.check(code=2))

    def test_losing_tests_is_a_failure(self):
        self.locked()
        self.write("app.py", GOOD)
        self.write("tests/test_app.py", "print('1 passed')\n")
        self.assertIn("only 1 tests ran, there were 2", self.check())

    def test_weakened_tests_must_be_explained(self):
        self.locked()
        self.write("app.py", GOOD)
        self.write("tests/test_app.py", TEST + "# @pytest.mark.skip\n")
        self.check()
        self.p("packet", code=0)
        self.assertIn("test skipped", self.read(self.run_dir + "/packets/critic.md"))
        self.assertIn("does not rule on T1", self.verdict("verifier", signals=[]))
        self.assertIn("BLOCK", self.verdict("verifier", signals=[{"id": "T1", "ok": "false", "why": "a test was skipped to get through"}]))

    def test_a_check_that_edits_the_project_is_refused(self):
        self.p("start", "spec.md")
        self.plan(regression=[{"id": "tests", "run": "echo x >> app.py"}])
        self.assertIn("changed the project's files", self.p("lock", "--skip-plan-review", "x", code=2))


class ReviewsMustBeReal(Case):
    def setUp(self):
        super().setUp()
        self.locked()
        self.write("app.py", GOOD)
        self.check()
        self.p("packet", code=0)

    def test_builders_and_twins_cannot_review(self):
        self.assertIn("Builders do not review", self.verdict("verifier", who="Builder X"))
        self.verdict("verifier", who="same one")
        self.assertIn("two different reviewers", self.verdict("critic", who="Same-One"))

    def test_any_edit_voids_a_review(self):
        self.verdict("verifier")
        self.write("app.py", GOOD + "# tidy\n")
        self.assertIn("voids it", self.verdict("critic"))
        self.assertIn("BUILD", self.p("status"))
        self.check()
        self.assertIn("verifier and critic", self.p("status"), "both are needed again")

    def test_blocks_stand_and_minor_points_do_not(self):
        self.verdict("verifier", findings=[{"severity": "minor", "what": "name"}])
        bad = [{"severity": "major", "what": "empty file crashes", "where": "app.py:4"}]
        self.assertIn("FIX", self.verdict("critic", result="FAIL", findings=bad))
        self.assertIn("does not erase it", self.verdict("critic", who="kinder one"))
        self.assertIn("FIX", self.p("status"))

    def test_thin_reviews_are_refused(self):
        self.assertIn("three attacks", self.verdict("critic", attacks=["looked fine"]))
        v = json.loads(self.read(".prove/tmp/v.json").split("```json")[1].split("```")[0])
        v.update(attacks=["a b c d e", "a b c d f", "a b c d g"], criteria=[{"id": "M1.1", "result": "PASS", "evidence": "ok"}])
        self.write(".prove/tmp/v.json", json.dumps(v))
        self.assertIn("no evidence", self.p("review", ".prove/tmp/v.json"))
        packet = self.read(self.run_dir + "/packets/critic.md")
        self.write(".prove/tmp/v.md", packet[packet.rindex('{\n  "role"'):])
        self.assertIn("does not say who", self.p("review", ".prove/tmp/v.md"), "an unanswered packet is not a verdict")

    def test_one_block_still_lets_the_other_reviewer_answer(self):
        self.verdict("verifier", result="FAIL", findings=[{"severity": "major", "what": "wrong total"}])
        self.assertIn("critic: PASS", self.verdict("critic"))

    def test_prove_can_start_the_reviewers_itself(self):
        self.write(".prove/tmp/judge.py", "import sys, json\nt = open(sys.argv[1]).read()\nv = json.loads(t[t.rindex('{\\n  \"role\"'):])\n"
                   "v['reviewer'] = v['role'] + ' cli'\nfor c in v['criteria']: c.update(result='PASS', evidence='read the code and traced rows')\n"
                   "v['findings'] = []\nif 'attacks' in v: v['attacks'] = ['sent nothing and got zero'] * 3\nprint(json.dumps(v))\n")
        self.write(".prove/config.json", json.dumps({"reviewers": {r: f"{PY} .prove/tmp/judge.py {{packet}}" for r in ("verifier", "critic")}}))
        self.assertIn("(started by prove.py)", self.p("judge", code=0))


class LoopsEnd(Case):
    def test_repairs_run_out_and_only_a_person_adds_more(self):
        self.locked()
        out = []
        for i in range(3):
            self.write("app.py", CODE + f"# {i}\n")
            out.append(self.check())
        self.assertIn("failed twice running", out[1])
        self.assertIn("STOPPED", out[2])
        self.check(code=3)
        self.p("extend", "--repairs", "1", "--by", "Sam", "--words", "one more")
        self.write("app.py", GOOD)
        self.assertIn("REVIEW", self.check())

    def test_a_missing_tool_costs_no_repair(self):
        self.locked(regression=[{"id": "tests", "run": "test ! -e gone || no-such-tool-here"}])
        self.write("gone", "")
        self.assertIn("repairs 0 of 3", self.check())

    def test_looks_need_fresh_evidence_and_words(self):
        self.locked(milestones=[{"id": "M1", "title": "t", "criteria": [{"id": "M1.1", "spec": "must be shown to the user", "claim": "c", "kind": "look"}]}])
        self.write(".prove/tmp/old.txt", "x")
        time.sleep(0.05)
        self.write("app.py", GOOD)
        self.assertIn("LOOK", self.check())
        look = ("look", "M1.1", "--saw", "a total of three under the table", "--file")
        self.assertIn("older than", self.p(*look, ".prove/tmp/old.txt", code=2))
        time.sleep(0.05)
        self.write(".prove/tmp/new.txt", "x")
        self.assertIn("REVIEW", self.p(*look, ".prove/tmp/new.txt", code=0))


class Tools(Case):
    def hook(self, host, event, env=None, **data):
        out = self.p("hook", event, "--host", host, stdin=json.dumps(data), code=0, env=env)
        return json.loads(out) if out.strip() else None

    def test_install_merges_and_uninstall_restores(self):
        mine = {"version": 1, "hooks": {"stop": [{"command": "./mine.sh"}]}}
        self.write(".cursor/hooks.json", json.dumps(mine))
        for _ in range(2):
            self.p("install", "--hosts", "desktop,terminal,codex", "--critic-model", "other-model", "--ci", "github", code=0)
        hooks = json.loads(self.read(".cursor/hooks.json"))["hooks"]
        self.assertEqual(len(hooks["stop"]), 2)
        self.assertEqual(hooks["stop"][1]["loop_limit"], 100)
        self.assertIn("model: other-model", self.read(".cursor/agents/prove-critic.md"))
        self.assertIn("model: inherit", self.read(".cursor/agents/prove-verifier.md"))
        self.assertIn("readonly: true", self.read(".cursor/agents/prove-critic.md"))
        self.assertIn('= "other-model"', self.read(".grok/workflows/prove-review.js"))
        self.assertIn('sandbox_mode = "read-only"', self.read(".codex/agents/prove-critic.toml"))
        self.assertIn("not seen yet", self.p("doctor", code=0))
        self.p("uninstall", code=0)
        self.assertEqual(json.loads(self.read(".cursor/hooks.json")), mine)
        self.assertFalse(os.path.exists(os.path.join(self.d, ".grok")) and os.listdir(os.path.join(self.d, ".grok")) and
                         any(f for _, _, f in os.walk(os.path.join(self.d, ".grok"))))

    def test_stop_holds_only_the_conversation_that_drives_the_run(self):
        cases = {"desktop": ("conversation_id", {"tool_input": {}}, lambda r: r["followup_message"]),
                 "terminal": ("sessionId", {"toolInput": {}}, lambda r: r["reason"] if r["decision"] == "block" else ""),
                 "codex": ("session_id", {"tool_input": {}}, lambda r: r["reason"] if r["decision"] == "block" else "")}
        self.locked()
        for host, (key, tool, text) in cases.items():
            field = next(iter(tool))
            self.assertEqual(self.hook(host, "pre-tool", **{key: "A", field: {"command": "python3 .prove/kit/prove.py resume"}}), {})
            self.assertEqual(self.hook(host, "stop", **{key: "B"}), {})
            self.assertIn("not proven yet", text(self.hook(host, "stop", **{key: "A"})))
            self.assertEqual(self.hook(host, "stop", **{key: "A", "status": "aborted"}), {})
            self.assertEqual(self.hook(host, "stop", **{key: "A", "reason": "shutdown"}), {})
        self.p("block", "--reason", "asked to stop", "--needs", "the person")
        self.assertEqual(self.hook("codex", "stop", session_id="A"), {})

    def test_stop_lets_go_when_nothing_moves(self):
        self.locked()
        self.hook("desktop", "pre-tool", conversation_id="A", tool_input={"command": "python3 .prove/kit/prove.py resume"})
        replies = [bool(self.hook("desktop", "stop", conversation_id="A", status="completed")) for _ in range(5)]
        self.assertEqual(replies, [True, True, True, False, True])

    def test_edits_to_rules_and_record_are_refused(self):
        self.locked()
        full = os.path.join(self.d, "accept", "rows.txt")
        self.assertEqual(self.hook("desktop", "pre-tool", tool_input={"file_path": full})["permission"], "deny")
        self.assertEqual(self.hook("terminal", "pre-tool", toolInput={"path": "spec.md"})["decision"], "deny")
        patch = "*** Begin Patch\n*** Update File: accept/new.txt\n"
        self.assertEqual(self.hook("codex", "pre-tool", tool_input={"command": patch})["hookSpecificOutput"]["permissionDecision"], "deny")
        for name in (self.run_dir + "/ledger.jsonl", self.run_dir + "/plan.json", ".prove/kit/prove.py"):
            self.assertEqual(self.hook("desktop", "pre-tool", tool_input={"file_path": name})["permission"], "deny", name)
        for name in ("app.py", ".prove/tmp/v.json", ".prove/learnings.md", "acceptance.md"):
            self.assertEqual(self.hook("desktop", "pre-tool", tool_input={"file_path": name}), {}, name)

    def test_normal_conversations_are_left_alone(self):
        self.assertEqual(self.hook("desktop", "stop", conversation_id="A", status="completed"), {})
        self.assertEqual(self.hook("desktop", "pre-tool", tool_input={"file_path": "spec.md"}), {})
        self.assertEqual(self.p("hook", "stop", "--host", "desktop", stdin="not json", code=0).strip(), "{}")
        self.assertEqual(self.p("hook", "stop", "--host", "desktop", stdin="{}", code=0, env={"GROK_HOOK_EVENT": "Stop"}), "")

    def test_demo(self):
        self.assertIn("fails now, good", self.p("demo", code=0))
        self.assertEqual(self.hook("desktop", "pre-tool", tool_input={"file_path": "prove-demo/expected.txt"})["permission"], "deny")
        self.write("prove-demo/greet.py", "import sys\nif len(sys.argv) < 2:\n    sys.exit(2)\nprint(f'Hello, {sys.argv[1]}!')\n")
        self.assertIn("REVIEW", self.check())
        self.both()
        self.assertIn("COMPLETE", self.check())
        self.p("demo", "--clean", code=0)
        self.assertFalse(os.path.exists(os.path.join(self.d, "prove-demo")))
        self.assertIn("No active run", self.p("status", code=2))

    def test_doctor_reports_hooks_it_has_seen(self):
        self.p("install", "--hosts", "desktop", code=0)
        self.hook("desktop", "stop", conversation_id="A")
        out = self.p("doctor", code=0)
        self.assertRegex(out, r"desktop: stop hook has run \| ok")
        self.assertRegex(out, r"desktop: pre-tool hook has run \| not seen yet")


if __name__ == "__main__":
    unittest.main(verbosity=2)
``````
