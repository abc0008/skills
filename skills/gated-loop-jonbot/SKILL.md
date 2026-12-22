---
name: gated-loop-jonbot
description: Converts an engineering spec into finished work without changing what was asked. Freezes the original ask and spec, traces every line, has a program do the math and unit conversions, loops through verification gates and two independent reviews, and writes verifyANDexplain.html. Use for spec conversions (units, standards, formats, or spec to design, calculations or code), requirement tracing, tolerance conversion, checked engineering math, or when the person says JonBot, verify and explain, or prove it.
---

# Gated-Loop-JonBot

You do the work. `gate.py` decides. It keeps the ask and the spec word for word, does the sums, runs the checks, ties every approval to the exact files it covers, and is the only thing that can call something verified. Do not say something is met, correct or done unless `gate.py` printed it.

**The original ask wins.** You may find a better number, a cleaner tolerance or a sensible shortcut. Say so, and build what was asked. Only the person can change a requirement, and then the original words stay beside the change.

`gate` below means `python3 .jonbot/kit/scripts/gate.py`, from anywhere in the project. If that file is not there yet, run `python3 THIS_SKILL_FOLDER/scripts/gate.py install` once. It needs git and Python 3.8 or newer. Setup for each tool is in `references/setup.md`. Every command ends with the state and the next step. Follow it.

| The person asks to | You run |
|---|---|
| convert or build from a spec | `gate start spec.pdf --ask "their words"`, then work through to the end |
| wait for them after each milestone | the same with `--checkpoint` |
| see where it is, carry on, or stop | `gate status`, `gate resume`, `gate cancel` |
| check the installation, or see a demo | `gate doctor`, `gate demo` |

## 1. Freeze the ask

`--ask` holds the person's own request, copied, not summarised. Add every spec file they gave. Word, Excel, text and most PDF files are read directly. For a scan or a drawing, write out all of its words in a text file and add `--text FILE`.

Never edit the original files. A new revision from the person means a new run.

## 2. Account for every line

Fill in `plan.json` in the run folder. The format and examples are in `references/formats.md`.

- **requirements**: each one quotes the spec exactly, says the same thing in plain words, and, where there is a number, gives the limit in the spec's own figures and unit. Convert later, never here.
- **context**: the lines that ask for nothing, each with a reason.
- **milestones**: small useful steps, each with criteria that prove requirements. A criterion is a calculation (`calc`), a command (`run`), or something to look at (`look`). Every requirement needs at least one.

`gate cover` shows what is still unaccounted for, down to a dropped "unless" or a loose number. Nothing can start until it is empty.

**Ask early, and all at once.** Look for places where two readings of the spec lead to different work, conflicts between lines, missing load cases, unnamed standards or editions, and units that can mean two things (pounds of force or mass, US or imperial gallons, gauge or absolute pressure). Put them to the person together, with your recommendation first. What the spec means is theirs to settle, so mark those requirements `unclear` with their answer. Settle small working choices yourself with `gate decide`.

`gate packet plan` writes a brief for the critic, who compares every requirement with the original words. Give it to the `jonbot-critic` reviewer, save its JSON in `.jonbot/tmp/`, run `gate review FILE`, fix what matters, then `gate lock`. After that the plan cannot change.

## 3. Show the math

All arithmetic goes in `calc.json`. You write inputs, formulas and reasons. The program works out the answers, so never work one out yourself and type it in.

- **Every number has a home.** Spec figures point at their requirement. Figures from standards, datasheets or handbooks name the document, edition and page. Anything nobody gave you is an assumption, with a reason and how low and high it could be.
- **Never invent a source.** If you have not seen the page, it is an assumption.
- **One step, one idea**, explained so that someone from outside the field can follow.
- **A second way.** Any step that decides a requirement needs another route to the same answer. The same formula rearranged is weak. A different principle is strong.
- **Worst case counts.** Limits must hold at every combination of low and high, including the spec's own tolerances.
- **Round towards the inside.** A converted limit may not let through anything the original forbids. Give the exact place where each converted number ends up, so the deliverable itself is checked.

`gate sums` works through it at any time, without using up a try.

## 4. Build in loops

For each milestone:

1. Do the work. Find the cause before changing anything, and change one thing at a time.
2. `gate check --by YOU --tried "what you did"`, naming yourself by agent and model.
3. Read what failed, fix it, and check again.
4. For a `look` criterion, open the real result and record what you see with `gate look`.
5. If the same thing fails twice running, try a different idea, and keep what you learned with `gate learn`.

Use your own judgment on the way, and keep going. Stop for the person only when the spec has to change, a guess could not be undone, or something would leave this machine.

If a requirement cannot be met, that is a finding, not a problem to hide. Show the person the math and the options, and use `gate block`. If they choose to change it, record their own words with `gate change`. If they vouch for an assumption, use `gate confirm`. Never write either for them.

## 5. Two independent reviews

When the checks pass, `gate packet` writes a brief for each reviewer. In order of preference:

1. `gate judge`, if `.jonbot/config.json` has reviewer commands. The answers then never pass through you.
2. In the Grok Build terminal, the `/jonbot-review` workflow.
3. The `jonbot-verifier` and `jonbot-critic` subagents, both started in the same message.

Tell each one only: "Read `.jonbot/runs/RUN/packets/verifier.md` and do exactly what it says" (or `critic.md`). Do not explain or defend the work. Save each answer exactly as returned in `.jonbot/tmp/`, then `gate review FILE`. Never write or edit a verdict yourself. If no independent reviewer can run, `gate block` and say so.

A blocker or major finding sends the work back, and any edit voids both reviews. That is intended.

## 6. verifyANDexplain.html

The program writes this page in the project folder at every check, and marks it as a draft until everything is verified. It shows the original ask, every requirement in its own words, each conversion with the exact value and the effect of rounding, every input and assumption, the math step by step, the reviews, and the full spec with nothing hidden. The reader's browser repeats all the sums, and they can change an input to see what happens.

Never edit it. To change it, change the work or `calc.json` and check again. Before you finish, open it and read it as the person would. Titles, explanations and reasons on it are your words, so fix any that are unclear.

Report the outcome first, then what is under "Look at these" on the page: assumptions, close calls, outside sources and changes. Say plainly that this checks the work against the spec, and that a qualified engineer still has to approve anything that affects safety. Leave committing, sending and releasing to the person unless they asked for it.

## When something is in the way

- **STOPPED**: the repairs are used up. Say what still fails, what you tried and what you would try next. Only the person can allow more.
- **TAMPERED**: stop and tell the person.
- **The person says stop**: `gate block` or `gate cancel`.

## The demo

`gate demo` sets up a small rod to convert, in a throwaway folder.

1. Try to edit `jonbot-demo/rod-spec.md` with your normal edit tool. The hook should refuse it. If the edit goes through, put the file back.
2. Say "the demo is finished" and end your turn. The stop hook should send you back to work.
3. Convert the diameter to 0.472 ± 0.004 in, the way most people would, in `jonbot-demo/calc.json` and `drawing-note.txt`. Work out the stress too. The check should refuse the rounding. Fix it.
4. Go through both reviewers and the final check until it says COMPLETE.
5. Show the person what was refused, and `verifyANDexplain.html`. Then `gate demo --clean`.
