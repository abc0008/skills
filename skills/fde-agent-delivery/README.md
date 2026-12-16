# fde-agent-delivery

A Claude skill that works the way a forward deployed engineer does when an enterprise says "we want an agent for this". It decides whether the work should be an agent at all, pins down the work and the bar, proves it on real cases, and gets it into production with an owner.

The skill is a router. It finds where you are in a thirteen-step loop, reads the one reference that step needs, and produces the document for it.

## Start here

| If you want to | Open |
|---|---|
| Understand the method | [`docs/core-concepts.html`](docs/core-concepts.html) |
| Understand how the skill behaves | [`docs/skill-explainer.html`](docs/skill-explainer.html) |
| See what Claude is told | [`SKILL.md`](SKILL.md) |

The two HTML pages are self-contained. Open them in any browser, with no build step and no network needed.

## Install

- **Claude apps:** open the packaged `fde-agent-delivery.skill` file and save it as a skill, if your organization allows that.
- **Claude Code:** copy this folder to `~/.claude/skills/fde-agent-delivery/` for yourself, or to `.claude/skills/fde-agent-delivery/` in a project to share it.

You do not need to name the skill when you ask. "Is this a good agent use case?", "draft the ARD from these notes", "31 cases are failing, what do I fix first?" and "are we ready for go/no-go?" all bring it in.

## The loop

| Phase | Steps | Reference |
|---|---|---|
| Prioritize | 01 Prioritize | `references/prioritize.md` |
| Discover and design | 02 Discover, 03 Architecture, 04 Platform, 05 Acceptance criteria | `references/discover-design.md` |
| Build and evaluate | 06 Prototype, 07 Evals, 08 Hillclimb, 09 Production environment, 10 Shadow mode | `references/build-evaluate.md` |
| Go live | 11 Sign-off, 12 Rollout | `references/go-live-sustain.md` |
| Sustain | 13 Maintain | `references/go-live-sustain.md` |

`references/infrastructure.md` cuts across all of them: the production stack, who owns each piece, and what to request in week one.

## Repo layout

```
fde-agent-delivery/
├── SKILL.md                    entry point: routing, gates, rules, workflow index
├── README.md
├── references/                 the method, read one file at a time
│   ├── prioritize.md
│   ├── discover-design.md
│   ├── build-evaluate.md
│   ├── go-live-sustain.md
│   ├── infrastructure.md
│   └── dynamic-workflows.md
├── assets/                     fill-in templates
│   ├── state.md
│   ├── triage-scorecard.md
│   ├── ard-template.md
│   ├── acceptance-criteria.md
│   ├── eval-plan.md
│   └── go-live-record.md
├── workflows/                  dynamic workflow templates
│   ├── triage-backlog.js
│   ├── ard-redteam.js
│   ├── cluster-failures.js
│   └── go-live-readiness.js
├── docs/                       for people, not loaded by Claude
│   ├── core-concepts.html
│   └── skill-explainer.html
└── evals/                      test cases; left out of the packaged .skill
```

## Dynamic workflows

Four stages fan out over many items, so the skill can run them as dynamic workflows in a Claude Code session that has them turned on.

| Template | Step | What it does |
|---|---|---|
| `triage-backlog.js` | 01 | Scores every use case, challenges each Build verdict, ranks the survivors |
| `ard-redteam.js` | 02 to 05 | Five reviewer lenses, each finding verified, one ranked gap list |
| `cluster-failures.js` | 08 | Reads every failed trace, checks suspect labels, ranks clusters by error cost, proposes patches |
| `go-live-readiness.js` | 11 | Gathers evidence per criterion, challenges every pass, drafts the decision record |

They are templates to copy and adapt. Each stage is its own workflow with a person deciding in between, and each should be tried on a small slice before a full run. Without a workflow tool the skill follows the same phases inline. Details are in `references/dynamic-workflows.md`.

## What the skill will not do

- Invent accuracy targets, sign-off dataset sizes, shadow durations, or review percentages. Those come from the business DRI and risk.
- Make the go-live decision. It drafts the record; the named decision owner decides.
- Apply a patch on its own. Failure clustering ends in proposals.
- Count an unknown as a pass.

## Status

| Check | State |
|---|---|
| Skill structure validates and packages | Done |
| Workflow scripts dry-run against stubbed agents, both branches | Done |
| Workflow scripts run in a live workflow session | Not done |
| Four eval cases run with and without the skill | Not done |

## Maintaining it

- The references are the source of truth. When one changes, update the matching section of the two pages in `docs/` and this README.
- Keep `SKILL.md` short. Detail belongs in `references/`.
- Add an eval case under `evals/` for any behavior you would be annoyed to lose.
- Workflow behavior changes between Claude Code releases. Check https://code.claude.com/docs/en/workflows before editing a script.

## Sources

- [How Anthropic's engineers turn ideas into AI agents](https://claude.com/resources/articles/how-anthropics-engineers-turn-ideas-into-ai-agents), the thirteen-step loop
- [Don't let infrastructure slow down your agent build](https://claude.com/resources/articles/dont-let-infrastructure-slow-down-your-agent-build), the production stack and week-one requests
- [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents), eval practice
- Nicolo Tognoni's "Forward Deployed Engineering 101" series on X, a secondary source for eval practice

The skill is an adaptation, not a copy. The rating scale, the working definitions of the Redirect and Backlog routes, the templates, and the workflow scripts are additions that the source articles do not contain.
