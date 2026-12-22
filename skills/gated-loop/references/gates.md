# Gate recipes

Contents: the fields, showing that a gate can fail, recipes by kind of work, scores that do not mislead, common mistakes.

## Fields

```json
{"id": "C1", "kind": "check", "claim": "Expired invites are refused",
 "run": "pytest -q tests/acceptance/test_invites.py", "known_bad": "baseline", "expect": "expired",
 "fail_codes": [1, 2], "blind_spot": "The email link itself", "covered_by": "L1", "when": "final", "timeout": 600}
```

```json
{"id": "S1", "kind": "score", "claim": "Large imports are quick",
 "run": "python bench/import.py", "read": "median_ms=([\\d.]+)", "better": "lower", "target": 800,
 "min_gain": 20, "repeat": 3, "blind_spot": "Small imports getting slower", "covered_by": "C2"}
```

- `fail_codes`: exit codes that mean "found a defect". Default is 1. pytest gives 2 when a module does not exist yet, and make gives 2 for any failure.
- `read`: a pattern whose first group is the number. Default is the last number printed.
- `target`: a number, or `null` to climb until the best has held against a different idea.
- `min_gain`: the smallest change worth having. The measured noise is used when it is larger.
- `no_baseline: true`: for something that does not exist yet.

If the project has `scripts/check.sh`, a `verify` skill or an eval suite, build gates on those instead of inventing new ones.

## Showing that a gate can fail

| `known_bad` | What it does | Use for |
|---|---|---|
| `"baseline"` | Runs the check on the code as it was at the first lock | New behaviour and bug fixes |
| `{"break": {"file", "find", "replace"}}` | Breaks one line, runs the check, puts it back | Checks that pass today, such as an existing suite |
| A command | Any command that must fail | A bad fixture or a recorded wrong answer |

Give `expect` some text from the right failure. A test that fails because of a typo in an import proves nothing.

## By kind of work

**Feature.** Acceptance tests from the user's side, written first and frozen. One check for each promise, one for something that should be refused. A look gate on the real screen or response. Full suite at the end.

**Bug.** Reproduce it as a failing check before touching the code. Then a second check near it, because the same cause usually breaks more than one case. Review gate: the cause was fixed, not the symptom.

**Migration or refactor.** A differential check: the same inputs through old and new, outputs compared, covering real and odd inputs. Keep the baseline outputs frozen. Add a check that nothing still uses the old path. For stored data, rehearse the way back.

**Performance.** A score on realistic data at realistic size, a check that results are identical, and a second score or check for what usually gets traded away, such as memory or small inputs.

**UI.** Checks for behaviour, then look gates at a phone and a desktop width, covering empty, loading, error and full states. Open the screenshot. A passing DOM test does not mean the page looks right.

**Prompt, agent or model quality.** A score on a fixed set of cases, and a second set held back and run with `"when": "final"`. If the first climbs and the second does not, you are fitting the examples. Track cost or latency as its own score.

**Data pipeline or report.** Row counts and totals against an independent source, a recomputation by another route, and a look at real rows. Tie-outs and variance have ready-made checks in `finance.md`.

**Open-ended work** (a game, an engine, a design). Start with the crudest fair score you can compute, such as win rate against the last best version. Improve the measure when it stops matching what you see, and record that as a rule change.

## Scores that do not mislead

- Measure what the user feels. A faster function in a page that waits on the network is not a faster page.
- Check the noise before celebrating. `prove` reports how much the baseline varies between runs, and a close win in a noisy score is measured again beside the old best before it counts.
- Run timings alone, not beside parallel agents.
- Pair each score with the thing most likely to be sacrificed for it.
- If a score improves and the result looks worse, believe your eyes and fix the score.

## Common mistakes

- A check that calls the same function it is testing to get the expected answer.
- Expected results copied from the current output without anyone checking them.
- Mocks for the very connection that is likely to fail.
- One big gate for everything. When it fails, you learn nothing about where.
- So many gates that each loop takes ten minutes. Move slow ones to `"when": "final"`.
