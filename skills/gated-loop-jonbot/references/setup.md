# Setup

## Install

Put the whole `gated-loop-jonbot` folder where the tool looks for skills, then run this once in each project, from the project folder:

```bash
python3 PATH_TO/gated-loop-jonbot/scripts/gate.py install --hosts auto
```

It copies the program to `.jonbot/kit`, so everyone on the project uses the same one, and adds what each tool needs next to anything already there. Running it again is safe.

| `--hosts` | Tool | What is added |
|---|---|---|
| `desktop` | Grok Build app, formerly Cursor | `.agents/skills`, `.cursor/agents`, entries in `.cursor/hooks.json` |
| `terminal` | Grok Build terminal | `.grok/skills`, `.grok/agents`, `.grok/workflows`, `.grok/hooks/jonbot.json` |
| `codex` | Codex | `.agents/skills`, `.codex/agents`, entries in `.codex/hooks.json` |
| `claude` | Claude Code | `.claude/skills`, `.claude/agents`, entries in `.claude/settings.json` |
| `generic` | Anything else | `.agents/skills` |

Name several with commas. Add `--critic-model ID` to give the critic a different model, ideally from another maker than the one that builds.

Then show that the gates work:

```bash
python3 .jonbot/kit/scripts/test_jonbot.py
```

That covers the program. Only a live run shows that the tool calls the hooks: trust the project's hooks if the tool asks (`/hooks-trust` in the Grok Build terminal, `/hooks` in Codex), open a new conversation, and ask for the JonBot demo. Afterwards `gate doctor` shows which hooks have really run. If one says "not seen yet", check that it is trusted, that the conversation is new, and that the path in its command works from where the tool runs it.

Without hooks everything still works. The agent is just not sent back automatically when it stops early.

## Stronger reviews

If a coding tool can be run from the command line without a conversation, let the program start the reviewers itself. In `.jonbot/config.json`:

```json
{"reviewers": {"verifier": "TOOL READ_ONLY_FLAGS", "critic": "OTHER_TOOL READ_ONLY_FLAGS"}}
```

The brief arrives on standard input, and `{packet}` stands for its path. Use the tool's read-only mode, and check the exact flags in its own help. Then `gate judge` runs both, and their answers never pass through the building agent.

## Merge gate

`install ... --ci github` adds a job that runs every proof again on each pull request. Add the project's own setup steps to it, commit `.jonbot/runs` after checking that nothing private is in it, and make the job required on a protected branch. In other CI systems the step is `python3 .jonbot/kit/scripts/gate.py ci`.

## What it cannot do

- The agent works under your account, so someone determined could get around local files. This catches shortcuts and mistakes, not sabotage.
- It checks arithmetic, units, rounding, tracing and coverage. It cannot tell whether a formula suits the case, a standard was read correctly, or a load case is missing. The two reviewers look for that, and an engineer still has to approve it.
- Quoting is checked word for word. Whether a drawing was read correctly is for the reviewers and you.
- `verifyANDexplain.html` and `.jonbot/runs` contain the full spec. Treat them as you treat the spec.

## Remove

`gate uninstall` takes out the skill, reviewers, workflows and hooks. Delete `.jonbot` to remove past runs too.
