#!/usr/bin/env python3
"""Claude Code hooks for a gated loop. Installed by `gate.py setup`.

  stop           keep the session working while the gates say there is more to do
  session-start  put the goal, last loops and learnings back in view
  pre-compact    tell the summary what must survive
  pre-tool       refuse edits to frozen files and to the record, and once the climb
                 has started, turn a first question back so Claude tries deciding

Each does nothing unless this project has an active goal. `stop` only holds the
session that is driving it. A crash here never blocks Claude.
"""
import fnmatch
import json
import os
import sys

os.environ["GATES_ROOT"] = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gate  # noqa: E402

RELEASE = ("COMPLETE", "NEEDS-APPROVAL", "STOPPED", "BLOCKED", "PAUSED", "NOT-LOCKED")
STALL = 3  # times to hold with nothing new recorded before letting go


def state_file():
    try:
        return json.loads(gate.read(gate.P["session.json"], "{}"))
    except json.JSONDecodeError:
        return {}


def stop(data, c):
    mine = state_file()
    if mine.get("session") and data.get("session_id") != mine["session"]:
        return None
    if any(t.get("status") in (None, "running", "pending", "in_progress") for t in data.get("background_tasks") or []):
        return None  # subagents or workflows are still working; Claude is woken when they finish
    s = gate.compute(c)
    if s["state"] in RELEASE:
        return None
    mark = f"{s['version']}:{len(gate.events())}"
    held = mine.get("held", 0) + 1 if mine.get("mark") == mark else 1
    mine.update(mark=mark, held=held)
    gate.write(gate.P["session.json"], json.dumps(mine))
    if held > STALL:
        mine.update(held=0)
        gate.write(gate.P["session.json"], json.dumps(mine))
        return {"systemMessage": f"Gated loop let go: nothing new was recorded after {STALL} reminders. "
                                 f"State {s['state']}. Next: {s['next']}"}
    return {"decision": "block", "reason":
            f"The goal is not met: {s['state']}, loop {s['loops']} of {s['budget']}. Next: {s['next']}\n"
            "Keep going on your own judgment. Record a call you make with `python3 .gates/bin/gate.py decide`. If the person "
            "asked you to stop, or no independent reviewer is available, run `gate.py pause --reason WHY`. If only they can "
            "supply something, `gate.py block --reason R --needs N`. Do not weaken a gate to finish."}


def recap(c, s):
    logged = gate.read(gate.P["log.md"]).strip().split("\n## ")
    recent = "\n## ".join([""] + logged[-3:]).strip() if len(logged) > 1 else ""
    return (f"Gated loop in progress in .gates/.\nGoal: {c['goal']}\nState: {s['state']}, loop {s['loops']} of {s['budget']}"
            + (f", best is loop {s['best']}" if s["best"] else "") + f"\nNext: {s['next']}\n\n{recent}\n\n"
            + gate.read(gate.P["learnings.md"]).strip()[-3000:])


def session_start(data, c):
    s = gate.compute(c)
    if s["state"] == "COMPLETE":
        return None
    text = recap(c, s)
    if data.get("session_id") != state_file().get("session"):
        text += "\n\nThis session is not driving the goal. If the person wants to carry on, run: python3 .gates/bin/gate.py resume"
    return {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text[:9000]}}


def pre_compact(data, c):
    s = gate.compute(c)
    if s["state"] == "COMPLETE":
        return None
    return ("A gated loop is running. Keep in the summary: the goal, the current approach and why it was chosen, what the "
            f"last loop showed, and any answer the person gave. State: {s['state']}. Next: {s['next']}. Everything else is "
            "in .gates/log.md, .gates/learnings.md and .gates/STATUS.md, so leave it out.")


def deny(why):
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": why}}


def question(data, c):
    """Mid-climb, send the first attempt back. Asking again straight after goes through, so nothing important is lost."""
    s, mine = gate.compute(c), state_file()
    if s["state"] not in ("CLIMB", "NEEDS-RUN", "CHANGE-APPROACH", "REPLAN", "NEEDS-LOOK", "NEEDS-REVIEW", "CHECK-BROKEN"):
        return None
    if mine.get("session") and data.get("session_id") != mine["session"]:
        return None
    mark = f"{s['version']}:{len(gate.events())}"
    if mine.get("asked") == mark:
        return None
    mine["asked"] = mark
    gate.write(gate.P["session.json"], json.dumps(mine))
    return deny("The climb has started and the person has asked not to be interrupted. Decide this yourself: take the option that "
                "best serves the goal and is easiest to reverse, then record it with `python3 .gates/bin/gate.py decide QUESTION "
                "--choice C --why W`. If a wrong guess would do harm that cannot be undone, reach outside this machine, or change "
                "what they asked for, ask again now and it will go through.")


def pre_tool(data, c):
    if data.get("tool_name") == "AskUserQuestion":
        return question(data, c)
    asked = data.get("tool_input") or {}
    path = asked.get("file_path") or asked.get("notebook_path")
    if not path:
        return None
    name = os.path.relpath(os.path.realpath(os.path.join(data.get("cwd") or gate.ROOT, path)), gate.ROOT)
    why = None
    if name.startswith(".gates" + os.sep):
        if name not in (os.path.join(".gates", "contract.json"), os.path.join(".gates", "learnings.md")):
            why = "gate.py writes this file. Use its commands."
    last = [e for e in gate.events() if e["event"] in ("lock", "unlock")]
    locked = last and last[-1]["event"] == "lock"
    if locked and gate.compute(c)["state"] != "COMPLETE":
        if name == os.path.join(".gates", "contract.json"):
            why = "The contract is locked."
        elif any(fnmatch.fnmatch(name, p.replace("**/", "*").replace("**", "*")) for p in c.get("frozen", [])):
            why = f"{name} is frozen: it decides what passes."
        if why and "gate.py writes" not in why:
            why += (" Fix the work, not the test. If the rule itself is wrong, tell the person, then: "
                    "gate.py unlock --reason WHY")
    if not why:
        return None
    return deny(why)


def main():
    if not os.path.exists(gate.P["contract.json"]) or os.path.exists(gate.P["swap.json"]):
        return
    data = json.load(sys.stdin)
    out = {"stop": stop, "session-start": session_start, "pre-compact": pre_compact,
           "pre-tool": pre_tool}[sys.argv[1]](data, gate.load_contract())
    if out:
        print(out if isinstance(out, str) else json.dumps(out))


if __name__ == "__main__":
    main()
