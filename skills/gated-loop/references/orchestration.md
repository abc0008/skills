# Orchestration

Contents: hooks, permissions, subagents, workflows and their inputs, when something is missing, running unattended, cost.

## Hooks

`gate.py setup` installs these. Each does nothing unless `.gates/` has an active goal.

| Event | What it does |
|---|---|
| `Stop` | Runs when Claude is about to finish. If the gates say there is more to do, sends it back with the next step. Only holds the session driving the goal. |
| `SessionStart` | Puts the goal, last loops and learnings back in view, including after compaction. |
| `PreCompact` | Says what the summary must keep. |
| `PreToolUse` on edits | Refuses edits to frozen files, the locked contract and the record. |
| `PreToolUse` on questions | Once the climb has started, turns the first attempt at a question back with "decide this yourself". Asking again straight away goes through. |

The Stop hook lets go when a person is needed, when the budget is used, when the loop is paused or blocked, while subagents or workflows are still running, and after three reminders with nothing new recorded. If the person says stop, run `gate.py pause --reason "..."`.

It differs from the built-in `/goal`, where a small model reads the conversation and judges whether the condition is met. Here the gates decide. Use one or the other: with both on, two judges can disagree about when to stop. Type `/hooks` to see that they are loaded.

Hooks are local to one checkout. For rules that must hold for everyone, add a deny rule such as `Edit(/tests/acceptance/**)` to `.claude/settings.json` and run the same checks in CI.

## Permissions

`gate.py access` builds one list from the contract and the project's files. `--grant` adds it to `.claude/settings.local.json`, which Claude Code picks up without a restart, and records exactly what it added. `--revoke`, finishing the goal, or `setup --remove` takes back those rules and nothing else.

Three groups, chosen so that the loop keeps moving:

| Group | What is in it | Effect on the loop |
|---|---|---|
| Runs | Project edits, web, subagents, workflows, git, the project's own tools, gate commands, and whatever `access` adds | None |
| Asks | Push, pull requests, publishing, deploys | Stops until the person answers, so it is kept to what leaves the machine |
| Refused | Force push, hard reset, `git clean`, sudo, Claude editing its own settings | Does not stop. Claude takes another route |

- `"level": "wide"` is the default. `"level": "all"` runs every shell command without asking. Offer it for a container, a virtual machine or a throwaway checkout, and say plainly that only the ask and refuse lists are left.
- Move something from "asks" to "runs" by putting the same rule in `access.allow`, once the person has agreed to it.
- Auto mode and this list work together. Auto mode sets aside very broad rules, such as every `python` command, and checks those itself. If it keeps blocking a service the person trusts, `/auto-mode-setup` teaches it.
- Rules match a command as usually written. They reduce prompts and slips, and they are not a wall. For that, use the sandbox or a container.
- An organization's own rules always win.
- Subagents get the same permissions as the main session.

A grant always goes to the person as a prompt, even in auto mode. Claude must not widen its own permissions by editing settings, and should not try.

## Subagents

Each brief should stand alone, because the agent has seen none of this conversation:

1. The goal, and why this part matters to it.
2. The task, and the files it owns.
3. The command that proves it.
4. Decisions already made, and the learnings that apply.
5. What to return.

Leave the method open. Ask what did not work as well as what did, and add the useful part to `learnings.md`. Treat a report as a claim: run its check yourself after merging. One agent per file at a time.

Model names in the agent files are aliases (`fable`, `opus`, `sonnet`), which follow the current version. Pin a full model name there if you need one.

## Workflows

Run by name, or ask Claude to run one with these inputs. Commit first, because worktrees start from a commit.

**`/gated-plan`** `{goal, context?, questions?, drafts?: 3, replan?: true}`
About 8 agents. Returns questions for the person, assumptions, ranked approaches, draft gates and slices. Ask the questions, then write the contract.

**`/gated-build`** `{goal, base, slices: [{id, task, files, check, level: "hard"|"routine", after?}], tries?, decisions?, learnings?}`
Two agents per slice. Refuses slices that share a file. Returns `merge` (confirmed commits), `redo`, and `learnings`. Slices with `after` wait for a second run. Merge the commits, then `gate.py run --by opus,sonnet`.

**`/gated-climb`** `{goal, base, measure, better, current, ideas: [{name, idea, level?}], files?, noise?, tries?, learnings?}`
Two agents per idea. Ideas should differ in kind. Every result is measured again by a different agent, one at a time, and anything that touched the measurement is disqualified. Returns the winner, the ranking and learnings, including from the ideas that lost. Merge the winner, measure it here, then consider combining the runners-up.

**`/gated-review`** `{brief, lenses?: [{name, look_for}]}`
Five agents plus one for each serious finding. `brief` is the full text from `gate.py brief`. Save `verdict` to a file for `gate.py verdict`.

A workflow cannot stop to ask the person something, so run one stage at a time and decide between them. Before editing a script, load `/workflow-authoring`.

## When something is missing

- **No workflows**: use the subagents directly with the same shape. Several builders at once, then a different agent to confirm.
- **No subagents**: work through the slices yourself. For the review, use a separate session:

  ```bash
  python3 .gates/bin/gate.py brief > /tmp/brief.md
  claude -p "$(cat /tmp/brief.md)" --model fable --effort high --allowedTools "Read,Grep,Glob,Bash" > /tmp/verdict.json
  python3 .gates/bin/gate.py verdict /tmp/verdict.json
  ```

- **Another engine** can build or review. Name it in `--by` or as the reviewer.
- **No git**: `restore` and `diff` still work. Worktrees do not, so run one builder at a time.
- **No hooks**: run `gate.py status` before ending a turn, and `gate.py resume` after a break.

## Running unattended

- Grant access first, then start in auto mode: `claude --permission-mode auto`. It lowers risk without removing it.
- Settle every question first. After that, decide and record.
- For the widest freedom, run in a container or cloud session with only the data and keys the work needs, and use `"level": "all"`.
- Set the budget to the time available: loops times minutes per loop. Pilot one full loop before leaving it.
- Commit after every improvement, on a branch.
- Leave pushes, merges, deploys and messages behind a human gate.

## Cost

Fan out when ideas or parts are truly independent. A single session is cheaper and often better for tuning, where each step depends on the last. Try a workflow on two slices or ideas before ten. Runs of more than 25 agents get a warning in Claude Code; say the count first.
