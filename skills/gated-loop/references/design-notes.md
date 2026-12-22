# Design notes

Read this before changing how the skill works.

## Rules the script enforces, and why

- Every gate must fail on something first, and names what it cannot see. A pass only means something if a fail was possible.
- Someone other than the builder reviews, and any edit voids the review.
- A check that crashes uses no loop and earns no pass.
- Minor findings never send work back, so reviews do not run forever.
- One ledger. The log and status page are written from it, so they cannot disagree.
- Verdicts and evidence are committed with the work, so they can be checked later.
- Model names live in the agent files and workflows only.

## Why it loops the way it does

- **A budget to use, not a cap to fear.** The early version allowed three loops, which rewarded stopping at the first version that worked.
- **Best so far, not latest.** Without a saved best, a bad idea becomes the starting point for the next one.
- **Noise first.** Small gains in a noisy score are usually nothing.
- **Forced change of approach.** Left alone, a loop polishes one idea. After a few loops without a gain, the idea is spent.
- **Learnings separate from the log.** The log is what happened. Learnings are what to do differently, and they carry over to the next goal.

- **Questions first, judgment after.** Interruptions are cheap before building and expensive during it. So questions are encouraged early, and later calls are recorded for the reviewer and the final report instead.
- **One approval.** Ask rules stop the loop and refusals do not, so asking is kept for what leaves the machine. Grants end with the goal, because wide permissions make sense for one job, not as a standing setting.

## Why hooks and not only instructions

Instructions fade in a long session and can be lost in compaction. Hooks run every time. They are kept few and quick, they do nothing without an active goal, and they always let go eventually.

They install into project settings because the skill has to work wherever it is stored, and packaged skills cannot carry hooks in their header.

## Sources

- Anthropic, "Getting the most out of Opus 5.6" and "Rethinking Claude Code best practices" (claude.dev, December 2026)
- Claude docs: "Prompting Claude Opus 5.6"; Claude Code pages on hooks, `/goal`, subagents, skills and dynamic workflows

Models and Claude Code change. When a new model arrives, retest effort levels, and take out any instruction that is only there to fix an older model's habit.
