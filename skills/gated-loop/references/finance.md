# Tie-out and variance

Both jobs are side A minus side B, by key, explained by transactions. One script checks both.

| | Tie-out | Variance |
|---|---|---|
| Side A | One system, such as the GL | Current period actual |
| Side B | The other system, such as the subledger | Prior period or budget |
| Key | Entity and account | Line, or LOB and line |
| Threshold | Usually 0.01: every break matters | Materiality, in dollars, percent or both |
| Unexplained | 0, or an agreed limit | A small share of each variance |
| Artifact | `tieout/breaks.csv` | `variance/commentary.csv` |

## Set up

```
tieout/
  config.json      frozen: how to compare
  sources/         frozen: the two extracts and the transactions
  breaks.csv       the artifact you build
gate-checks/       frozen: the checks and a synthetic sample
```

Copy `gate-checks/sample-tieout/config.json` (or `sample-variance`) and adjust it. Paths are relative to the config, so sources become `sources/gl.csv`. The options are listed at the top of `finance_checks.py`.

- **sign**: use -1 on a side that stores liabilities or expenses the other way round. Settle this before building. Mixed sign conventions are a common cause of false breaks.
- **control_rows, control_total**: raw figures before the sign is applied. Take them from somewhere other than the extract, such as the trial balance or a count run on the source system. Copying them from the file they are meant to check proves nothing.
- **support**: transactions with `id`, `side` (a or b), the key columns and `amount`. If detail is only available on one side, load it for that side and leave the rest `unexplained`.
- **threshold_rule**: `either` flags a key that breaches dollars or percent. `both` needs both.

`finance_checks.py diff CONFIG` lists every difference over the threshold, largest first. Start there.

## Build the result

One row per cause, so a key with two causes gets two rows. Columns: the key columns, `cause`, `amount`, `evidence`, `text`.

- **cause**: a short label. Tie-out: timing, duplicate, missing, sign flip, transposition, wrong entity, mapping. Variance: the driver itself, such as open positions, volume, rate, early renewal.
- **amount**: signed, A minus B.
- **evidence**: transaction ids joined with `;`. Side A counts as plus and side B as minus, and they must sum to the amount. Each id is used once.
- **text**: one or two sentences. Dollar and percent figures are checked against the data at the precision written.

Label anything you cannot support `unexplained`. That is a finding, not a failure to hide. A vague cause such as "other" or "volume" with no evidence is worse, because someone will rely on it.

## What the checks miss

- **Offsetting errors inside one key.** They net to zero and never appear. Cut the comparison finer, or match transactions one to one.
- **The wrong extract, loaded perfectly.** Period, version and entity scope are for the reviewer.
- **A true transaction under the wrong cause.** The arithmetic holds either way: in testing, relabelling a duplicate as timing passed all six checks. The reviewer works from the transactions to a cause first, then compares.
- **Direction words, basis points, counts and dates** in the commentary.
- **A cause that only restates the variance.** "Expense rose on higher spend" passes every check.

## First run on a month you already know

Use a closed month with known breaks. Keep the answer key outside the project folder and leave it out of the prompt. When the loop reaches `NEEDS-REVIEW` or `COMPLETE`, grade it:

```bash
python3 gate-checks/finance_checks.py score tieout/config.json tieout/breaks.csv /path/to/answers.csv
```

It reports breaks found, false alarms and causes right. The answer key has the key columns plus `cause`; use the same labels, or list the mismatches and judge them yourself. If the gates said GO and the score disagrees, the gates have a hole. Add a gate for it. That is worth more than fixing the one row.

## Boundaries

- A clean loop produces a reviewed list or commentary. Posting an entry or sending the result is a separate approval.
- Run it where the data is allowed to be. If the data cannot leave the bank's environment, run there or mask it first.
