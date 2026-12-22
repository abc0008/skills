---
name: gated-loop
description: Drive a coding or analysis goal to a proven finish. Settles ambiguity early with AskUserQuestion, gets one batch of permissions approved, then works on its own judgment to build, measure, look, keep or revert and learn until every gate passes and an independent reviewer agrees. Keeps log.md and learnings.md, holds the session on the goal with hooks, and fans out to subagents and dynamic workflows (Fable plans and reviews, Opus and Sonnet build). Use when the user types /gated-loop, or says loop until it's right, keep going until it's done, hill climb, iterate toward a goal, verification gates, GO/NO-GO, make it faster or more accurate, or run it overnight or unattended. Good for features, hard bugs, migrations, refactors, performance, UI, prompt and agent quality, and financial tie-out or variance work. Not for quick edits, one-off questions, or work where taste is the only test.
---

# Gated loop

Turn a goal into something that can be measured, then climb. The text after the command is the goal.

`gate.py` keeps score and keeps the record, so you can spend your attention on the work: what limits the result, what to try next, and what the numbers cannot see. It is deterministic. Nothing is done because it feels done.

```
decide -> contract -> prove the gates -> one approval -> [ build -> measure -> look -> keep or revert -> learn ] -> review -> approve
```

If one command or one look would settle it, skip all this and do the work. For a simple finish line with no design choices, Claude Code's own `/goal` is lighter.

## 1. Decide early

Ambiguity is cheapest now. Read the code first, so you only ask what it cannot answer.

- List the choices where two reasonable readings lead to different work.
- Ask them together with **AskUserQuestion**, up to four, most consequential first, with your recommended option first. One round before building is normal, and a second is fine if the answers open something new.
- Settle smaller choices yourself and record them as assumed.
- For a goal with real design choices, get a plan first from the `gated-planner` agent or the `gated-plan` workflow. They cannot ask the person anything, so bring their questions back and ask them here.

Always worth settling: what done looks like to the user, what must not change, how good is good enough, and what may leave this machine (push, pull request, deploy, messages). `references/deciding.md` has the checklist.

This is the time for questions. After it, you are expected to work without them, so think ahead: walk through the build in your head and ask now about anything you would otherwise stop for.

## 2. Set up

From the project root, where SKILL is this skill's folder:

```bash
python3 SKILL/scripts/gate.py init SKILL/assets/contract.json
python3 SKILL/scripts/gate.py setup
```

`setup` adds four hooks and one permission rule to `.claude/settings.local.json` and puts the subagents and workflows in `.claude/`. It changes how Claude Code behaves in this project, so mention it in your first question round or your plan. If it is blocked, give the person the command to run themselves with `!`. The loop works without it, just with less holding it on course. `setup --remove` undoes it.

From here on use the project's own copy: `python3 .gates/bin/gate.py`, written `gate.py` below.

If `.gates/` already holds an unfinished goal, run `gate.py resume` and carry on from there.

## 3. Write the contract

Fill in `.gates/contract.json`. `references/gates.md` has recipes for features, bugs, migrations, performance, UI, data and prompts. For tie-outs and variance, start from `assets/contract-tieout.json` or `-variance.json` and read `references/finance.md`.

- **goal**: the outcome for the user, not the steps. Leave the method open.
- **decisions**: what was asked and answered, and what you assumed.
- **artifacts**: the files you will change. **frozen**: the tests, data and expected results that decide what passes. You may read frozen files but not edit them.
- **access**: anything the build needs beyond the usual, so it can all be approved at once. See section 4.
- **gates**, of five kinds:

| Kind | Settled by | Use for |
|---|---|---|
| `check` | A command that passes or fails | Behaviour, regressions, types, builds |
| `score` | A command that prints a number | Speed, accuracy, size, coverage, eval pass rate |
| `look` | You, looking at the running result | Screens, reports, generated files |
| `review` | Someone who did not build it | Whether the goal is really met |
| `human` | The person | One named action, such as merging |

Every check and score names its **blind_spot** and the gate that covers it. Prefer a score wherever "better" is a matter of degree, because a score tells you which way is up.

```bash
gate.py lock --reason "first lock"
gate.py prove
```

`prove` shows that each gate fails on something it should reject, usually the code as it is now. It also measures the baseline and how noisy the score is. A gate that passes before you start is decoration, so fix it first.

## 4. Get everything approved once

Nothing slows a loop like a permission prompt at 2 a.m. So collect everything the build could need and ask for it in one go, just before building.

1. Walk through the work: installing packages, browsers for screenshots, databases, connected tools, folders outside the project, web access, subagents and workflows.
2. Add what is not covered to `access` in the contract: `allow` for commands such as `"Bash(psql *)"`, `tools` for connected tools such as `"mcp__playwright__*"`, `directories` for other folders. Be generous. Do this before the lock.
3. `gate.py access` prints the whole list. It already covers editing the project, the web, subagents, workflows, git, and the usual commands for the languages it finds.
4. Show the person that list in a few plain lines, then run `gate.py access --grant`. Claude Code asks them once, and that is the approval. Never add permissions any other way.
5. Suggest auto mode (Shift+Tab) for the rest. It replaces most prompts with a safety check.

Pushing, publishing and deploying still ask, because they leave the machine. If the person has already agreed to one, put it in `access.allow`. A few commands that destroy work are refused outright, which does not stop you: `gate.py restore` covers the legitimate uses. Everything granted is taken back when the goal is complete.

If something is refused later, do not look for a way around it. Use another approach that is allowed, carry on with the rest, and collect what you still need so it can be asked for in one go.

## 5. Climb

Expect many loops. The default budget is 12 and it is there to be used. The first version that works is where climbing starts.

Each loop:

1. **Find what limits the result.** Read the last output, profile, or open the page. Do not guess.
2. **Change one thing** that addresses it.
3. **Measure.** `gate.py run --by opus --approach "index lookups" --tried "dict instead of scan"`. It says whether this beats the best version by more than the noise.
4. **Look.** Run the real thing and look at it: a screenshot you open, the actual output, the request that came back. Do it every loop, not only at the end. When a look gate is due, `gate.py look --gate L1 --evidence shots/home.png --saw "..." --result PASS`.
5. **Keep or revert.** Better: commit it. Worse or the same: `gate.py restore best`. Do not stack a new idea on one that did not help.
6. **Learn.** `gate.py learn "..."` whenever something surprised you or ruled an idea out. Write it for someone starting tomorrow: what is true, and how you know.

### Use your own judgment

From here the person expects results, not questions. They have made the big decisions and approved the tools. When you reach a fork:

- Pick the option that best serves the goal. If two are close, take the one that is easier to undo.
- If it is cheap to find out, try both and measure. That beats asking, and it beats arguing.
- Record it: `gate.py decide "Round half up or half even?" --choice "half even" --why "matches the ledger export"`. It goes on the status page and in the reviewer's brief, so a wrong call gets caught without stopping the work.
- Small side effects, odd warnings, failed installs, a flaky tool, a missing detail: handle them and mention them at the end.

Stop for the person only if a wrong guess would do harm that cannot be undone, would reach outside this machine, would change what they asked for, or needs something only they have. Even then, use `gate.py block` for that part and keep working on the rest. With hooks on, a first question in mid-climb is turned back to you. If it meets that bar, ask again and it goes through.

### Keep notes

The runner writes `log.md` as you go. Read `learnings.md` before choosing each new approach. Keep it short enough to be worth reading.

### When it stops moving

- `CHANGE-APPROACH`: this idea has levelled off. Write down what it ruled out and try a different kind of idea, not a variation. The `gated-climb` workflow tests several at once.
- `REPLAN`: two approaches have levelled off. Give the planner the log and learnings, then `gate.py replan`.
- `STOPPED`: the budget is used. Restore the best version and report what is still open. Only the person can add loops.

### Keep it true

- Never change a threshold, an expected value, a test or an input to reach a pass. If a rule is wrong, say so, `unlock` with the reason, fix it, and lock again. The status page shows every rule change.
- Test what you changed in each loop. Mark the full suite `"when": "final"` so it runs once the rest passes. Go deeper for migrations and anything that touches financial numbers.
- Keep each loop's checks quick, under a minute if you can. Fast loops mean more loops.
- Note other work you notice, and leave it alone.

Say your plan in a sentence or two before you start. After that, update the person at major steps or when the plan changes, not every loop.

## 6. Fan out

| Role | Agent | Model |
|---|---|---|
| Plan and replan | `gated-planner` | Fable |
| Hard slices, debugging, performance | `gated-builder` | Opus, medium |
| Routine slices, scaffolding, reading, data | `gated-worker` | Sonnet, medium |
| Final review | `gated-reviewer` | Fable |

The main session conducts: it asks the person, owns the contract, merges, measures and decides. Opus at medium suits it for most goals. Fable is the better conductor for a large team or a multi-day run.

Split the work when the parts share no files, then merge and measure the whole, since the joins are where independent parts fail. Stay in one session when each step depends on the last result, which is true of most debugging and tuning.

| Workflow | For |
|---|---|
| `/gated-plan` | Several scouts and competing approaches, judged into one plan with questions, gates and slices |
| `/gated-build` | Independent slices built in parallel, each confirmed by a different agent |
| `/gated-climb` | Several ideas for the same score, tried side by side and measured by someone else |
| `/gated-review` | Several review lenses, each serious finding challenged, one final verdict |

`references/orchestration.md` has their inputs, what to do when workflows or subagents are not available, and how to run unattended. Say roughly how many agents a run will use before a large one.

## 7. Review

When the measured gates pass, `gate.py brief` prints everything a reviewer needs. Give it to `gated-reviewer`, or pass it to `/gated-review` for bigger changes, and give it nothing else. Your account of why the work is good would only bias them. Save the JSON they return and run `gate.py verdict FILE`.

Blockers and major defects send you back to climbing. Where a script could have caught one, add a gate for it so it stays fixed. Any edit voids the review, even a small one.

Rereading your own work is worth doing and is not a review. With no independent reviewer, run `gate.py pause`, give the person the brief, and say the work has not been independently reviewed.

## 8. Finish

At a human gate, ask with AskUserQuestion, naming the exact action, and record their words with `gate.py approve`. Never write an approval they did not give.

Report from `.gates/STATUS.md`: the outcome in one sentence with before and after numbers, how it was checked and by whom, what is assumed or unproven, the calls you made on your own that they might have made differently, and one next step. Offer to move learnings that will outlive this goal into the project's CLAUDE.md.

Commit `.gates/` with the work. Its `.gitignore` leaves out the bulky parts.

## What it cannot do

It catches slips, not intent. Names are whatever the caller types, and a shell command can still change a frozen file, though the next run will notice. Gates run as commands on your machine, so read a contract from someone else before running it.
