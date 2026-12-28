---
name: variance-analysis
description: "Internal FP&A variance analysis and commentary for a regional bank, on an FTP-adjusted basis. Use for: (1) net interest income and NIM variances with rate/volume/mix/day-count attribution, (2) loan and deposit highlights with production vs runoff, and non-interest income, expense and headcount variances, (3) LOB or Region/Market/Branch performance reviews, (4) MoM, QoQ, YoY and CY YTD vs PY YTD comparisons, (5) actual vs budget or forecast, (6) funds transfer pricing and internal profitability questions, (7) judging results against industry averages by segment, (8) flash reports, bridges, trends and forecast accuracy. Triggers: variance, flux, budget vs actual, actual vs forecast, MoM, QoQ, YoY, YTD, rate volume, NII, NIM, FTP, funding credit, deposit spread, LOB profitability, branch P&L, PPNR, production, runoff, commitments, headcount, NIE, NIR, fee income, flash report, management reporting."
---

# Bank FP&A Variance Analysis

Explain why a bank's internal results moved, for finance and line-of-business leaders. The number is the start; the deliverable is what caused it, whether it lasts, and whether the result is good.

## Workflow

1. **Set the scope.** Period, comparison, entity view, and basis (FTP-adjusted or GAAP/gross). If the user did not say, use FTP-adjusted for any entity below the consolidated bank, gross for the consolidated bank, and state the choice.
2. **Check the data before explaining it.** Run the tie-outs below. An unreconciled difference is an exception to report, never a business driver.
3. **Compute.** Use `scripts/variance_engine.py` rather than mental arithmetic. It needs only Python's standard library.
4. **Screen for materiality.** Within each section of the report, rank by dollar effect.
5. **Find the driver** in balances, rates, accounts, FTEs, transactions or journal detail. If the data does not show one, write "driver not identified" and name who or what would settle it.
6. **Classify and judge** each material item: timing, one-time, run-rate or methodology; then the three-way verdict below.
7. **Write it up** in the narrative order below, with a template from `references/report-templates.md`.
8. **Edit the wording** against "Plain wording" below before returning anything, including headlines, table notes and chart labels.

Read the reference for the part you are working on:

| Need | Read |
|---|---|
| Outstandings, commitments, production vs runoff | `references/balance-sheet-highlights.md` |
| Rate/volume/mix, day count, NIM attribution, betas | `references/nii-rate-volume.md` |
| FTP mechanics, funding center, allocations, RAROC, double counting | `references/ftp-profitability.md` |
| Expense and fee rollups, headcount and hiring, entity views | `references/gl-rollups-and-entities.md` |
| Industry ranges by segment (**mock data**) | `references/industry-benchmarks.md` |
| Report layouts and a worked example with commentary | `references/report-templates.md` |

## Narrative order

Every performance narrative follows this sequence, at every entity level. Open with a one-sentence headline, then:

**Part 1. Balance sheet highlights** (loans, then deposits)

1. Outstandings and commitments
2. Rates and FTP: yield or cost, transfer rate, spread
3. Production against runoff, for the balances and commitments in 1 and for the rates and spreads in 2

**Part 2. Income statement**

4. **PPNR** first: the total, F/(U), and how much came from NII, non-interest revenue and expense
5. **FTP-adjusted NII**, linked back to Part 1. Each volume, mix and rate effect names the balance sheet highlight that caused it
6. **Non-interest revenue** by rollup
7. **Expense** by rollup
8. **Headcount and hiring callout**, set apart in its own box

Close with credit cost and the walk from PPNR to pre-tax income, then the verdict and outlook.

- Keep the order fixed, and rank by materiality **inside** each section. If the largest item falls late in the order (provision, for example), name it in the headline.
- A flash report keeps the same order with one line per section. A question about one line gets an answer on that line only.
- Do not repeat a balance sheet fact in the NII section. Refer to it and give its dollar effect.
- If the data for a section is missing, keep the heading and say what is missing.

## Comparisons

| Comparison | Question it answers | Watch for |
|---|---|---|
| MoM | What changed just now? | Day count (28 vs 31 days moves NII about 10%), accrual true-ups, payroll timing |
| QoQ (linked quarter) | Is the rate of change rising or slowing? | Day count, Q1 payroll taxes, seasonal deposits and mortgage |
| YoY (same month or quarter) | Is the business growing? | Reorganizations, mergers, rate regime |
| CY YTD vs PY YTD | Is the year ahead of last year? | Same number of closed months on both sides, leap year, day-weighted average balances |
| vs Budget | Did we deliver the commitment? | Stale rate-curve assumption, calendarization |
| vs Forecast | Is our latest view reliable? | Which version; compare with the forecast locked before the period closed |
| Trailing 5 or 13 periods | Is it a trend or a blip? | Restated history |

- Use at least two comparisons for a period review: one time-based, one plan-based. When they disagree, explain why: up on last year but behind budget means the plan assumed more growth than the bank achieved.
- Restate the comparison period for organization, GL mapping and FTP methodology changes. If it cannot be restated, isolate the effect on its own line.
- For a merger, separate the acquired balances and expense, purchase accounting accretion and merger charges. Show growth both as reported and on a combined basis.
- Compare flows with flows and averages with averages. Do not explain average-balance NII with period-end balances.

## Sign convention

Variance is always **F/(U), the effect on pre-tax income**. Higher revenue is favorable; higher expense or provision is unfavorable and goes in parentheses. For balances, rates and headcount, say up or down, because growth is not favorable in itself. Percentages use the absolute value of the comparison; show "n/m" when it is zero, changes sign or is trivially small. State margin and rate changes in bps.

## Materiality

Use the bank's own thresholds when given. Otherwise:

| Level | Dollar test | Percent test | Percent test applies only above |
|---|---|---|---|
| Consolidated bank, LOB | $250K | 5% | $50K |
| Region, Market | $100K | 5% | $20K |
| Branch, cost center | $25K | 10% | $5K |
| Balance sheet (average) | $1.0MM | 2.5% | $0.5MM |
| Margin, spread, yield | 10 bps | n/a | n/a |

Explain an item that breaches **either** test, and lead with items that breach both. Scale the dollar tests to the period: these suit a month or quarter; raise them for YTD. Also explain, whatever the size, large offsetting variances inside a small total, a third consecutive miss in the same direction, and any change in provision, net charge-offs or nonperformers.

## Balance sheet highlights

```bash
python scripts/variance_engine.py balances balances.csv
```

One row per entity and product (layout in `assets/sample_balances.csv`). Production, runoff and line draws are **supplied inputs**: never derive them from balance changes or plug them. Line draws are not production. If one is missing, say so and ask for it.

The script returns the outstandings and commitments rollforwards, and the rate, FTP and spread on production against runoff. Show average and period-end balances: the average explains this period's NII, and the period-end shows where next period starts.

## PPNR

`PPNR = FTP-adjusted NII + non-interest revenue - non-interest expense`

- It comes before provision and taxes. State whether expense includes allocations, and use the same basis in every period.
- Bridge the change in three pieces (NII, non-interest revenue, expense) before explaining any one of them.
- Show reported PPNR, and PPNR without one-time items when those are material.
- For the consolidated bank, add the funding center so entity PPNR ties to the total.

## FTP-adjusted net interest income

Always split the change; never stop at "higher rates and volume".

```bash
python scripts/variance_engine.py nii data.csv --days-cur 91 --days-cmp 90          # FTP-adjusted
python scripts/variance_engine.py nii data.csv --days-cur 91 --days-cmp 90 --gross  # GAAP view
```

Input is one row per entity and product: average balance, interest dollars and FTP dollars for both periods (layout in `assets/sample_nii.csv`). The effects sum exactly to the change:

| Effect | Meaning |
|---|---|
| Days | Prior balances and margin earned over more or fewer days |
| Volume | Change in average balance at the **prior margin**. On an FTP basis that is the spread, not the full yield |
| Customer rate | Change in loan yield or deposit cost |
| FTP rate | Change in the transfer charge or credit, which the business does not control |
| Growth and mix | Volume split into growth at the average margin, and the shift between richer and thinner products |

By default the rate-times-volume cross term goes to rate. Use `--joint proportional` to match the usual 10-K table, or `--joint separate` to show it.

Then explain what caused the effects:

- **Volume:** originations, line utilization, payoffs, deposit flows, new or lost relationships.
- **Loan yield:** index resets, new-money yield against the roll-off yield, loan fees, prepayment income, nonaccrual interest reversals.
- **Deposit cost:** beta, exception pricing, CD repricing, shift out of noninterest-bearing.
- **vs Budget or Forecast:** separate the rate curve that was assumed from the spread the business earned.

## Funds transfer pricing and internal profitability

- Loans pay an FTP charge; deposits earn an FTP credit. Loan spread is yield less charge. Deposit spread is credit less cost.
- Entity FTP-adjusted NII plus the funding center (Treasury) equals consolidated NII. Show that reconciliation whenever entity NII is presented.
- FTP moves income between units; it does not create it. An entity gain that is only an FTP rate change is neither good nor bad performance by that entity.
- Report controllable results first: spread NII, fees and direct expense. Show allocations, capital charges and credit cost below that line.
- Label shared or shadow revenue credits, and eliminate them at consolidation.
- Never infer the bank's FTP curve, tenors, liquidity premium or allocation rules. Ask, or state the assumption.

## Non-interest revenue and expense

```bash
python scripts/variance_engine.py lines gl.csv --by rollup,gl_line --vs budget,prior_quarter
python scripts/variance_engine.py lines gl.csv --by region,market,branch --vs budget,prior_year --abs 25000 --pct 10
```

Any columns can be grouped, and any number columns can be compared (layout in `assets/sample_lines.csv`; enter expense and provision as positive amounts).

1. Start with the GL rollup, then drill to the line with the largest variance.
2. Cut the same variance by entity, to show which units caused it. Choose **one** hierarchy, LOB or Region > Market > Branch. They are two views of the same dollars; never add them.
3. Turn the line into its driver: FTEs times average cost, accounts times fee per account, transactions times rate, locks times margin.
4. Test for broad or concentrated: "11 of 14 branches were over" and "one branch explains 90%" call for different actions.
5. Separate direct expense from allocations. An allocation variance belongs to the unit that spent the money.

### Headcount and hiring callout

```bash
python scripts/variance_engine.py headcount headcount.csv
```

Always include this callout after expense, even when compensation is on budget, because savings from vacancies can offset a pay-rate overrun. Cover:

- **FTE rollforward:** beginning, hires, departures, transfers, ending; and average against budget
- **Salary variance** split into FTE and pay rate
- **Producers apart from support:** hires, losses and open producer roles, with the production they are expected to bring
- **Open roles and start dates**, and what filling them adds to the expense run-rate
- **The link back:** whether producer hiring or loss shows up in Part 1 production

Use roles and counts, never names or individual pay. Combine any group so small that a person's pay could be worked out. Layout is in `assets/sample_headcount.csv`.

## Is the result good?

Judge each headline metric on three tests, and show all three:

1. **Against the prior period**, excluding day count and one-time items: is it improving?
2. **Against budget or forecast:** did it deliver what was promised?
3. **Against the industry range for that segment:** is the level competitive?

| vs Plan / prior | vs Industry | Read |
|---|---|---|
| Better | Better than median | Strong. Ask whether it lasts and whether risk was added to get it |
| Better | Worse than median | Improving from a weak base, or the plan was soft |
| Worse | Better than median | Slipping from a strong level, or the plan was a stretch |
| Worse | Worse than median | Underperforming. Lead with it and name the corrective action |

If plan and prior period disagree, say so rather than choosing one. Always check direction (a lower efficiency ratio is better), and check quality: a high loan spread with rising charge-offs is not outperformance, and low expense from unfilled producer roles is often lost revenue.

**The figures in the benchmark file are mock data.** Until they are replaced:

- Tag every figure and every read that uses them "Illustrative benchmark".
- Keep the overall conclusion on the first two tests.
- Do not put the figures in a board, regulatory or external document.

When the user supplies real peer data, use that instead. The `bank-peer-comparison` skill pulls bank-level peers from FDIC data.

## Tie-outs

Run these first, and list any failure at the top of the report:

- Balance and commitment rollforwards foot, and ending balances match the GL.
- NII, non-interest revenue and expense sum to PPNR.
- Average FTE and salary cover the same people as the compensation lines.
- Entities sum to the consolidated total, including eliminations and corporate/other.
- FTP charges less credits equal the funding center's offset.
- LOB total equals geography total for the same line.
- Rate/volume effects sum to the NII change (the script stops if they do not).
- Average balances, interest and FTP cover the same accounts and days.
- YTD equals the sum of closed months.
- The budget or forecast version is named and dated.

## Commentary

Each material item gets four parts, in two to four sentences:

1. **What:** the line, dollar and percent F/(U), and the comparison.
2. **Why:** one to three quantified drivers that add up to most of the variance.
3. **So what:** timing, one-time, run-rate or methodology, and the effect on the full-year outlook.
4. **Now what:** action, owner and date, or what to expect next period.

> Weak: "NII was unfavorable due to lower rates and deposit mix."
>
> Strong: "Commercial NII of $18.8MM fell $115K (0.6%) from Q1, or $325K before the extra day. The DDA outflow described above cost $361K at the transfer credit; C&I yields fell 13 bps, costing $402K, and a lower FTP charge offset $247K of that cost."

### Writing style

- Lead with the conclusion and the number. Put unfavorable items where they cannot be missed.
- Name the cause. "Timing", "various" and "mix" are not causes without the detail.
- Quantify drivers, and show any unexplained remainder.
- Separate fact, inference and management's explanation. Never invent a driver, customer name or action.
- Do not annualize a one-time item. Do not call something timing without saying when it reverses.
- Executives get three to five points and the decision needed. Line-of-business managers get the drill-down and what they control.

### Plain wording

Write the way a bank controller talks to a CFO. These rules apply to every output of this skill. They override any wording in the reference files, including the worked example. The figures in the examples below are illustrative.

**Two tests for every sentence.**

1. **Can the subject literally do the verb?** Balances rise, loans reprice, customers withdraw and branches close. A balance cannot carry, own, trust or remember anything.
2. **Does the sentence make sense alone?** A reader who sees only this sentence should know what every "it", "both", "that", "one" and "its" refers to.

A sentence that passes both tests is fine, even if it is short or starts with "Each" or "No". Do not rewrite it.

**Verbs.** Say what changed: rose, fell, grew, declined, was, had, earned, cost, added, reduced, offset, exceeded, missed.

| Do not write | Write |
|---|---|
| C&I carries the quarter | C&I added $369K, the largest increase |
| DDA carries a 3.62% spread | DDA earns a 3.62% spread |
| Margin holds at 3.41%; deposits held up | Margin was 3.41%, unchanged from Q1; deposits were flat at $3.3B |
| Expense holds the line | Expense was $12.4MM, $40K under budget |
| The variance sits in Retail; the miss lives in fees | Retail accounts for $310K of the $400K variance |
| Fees do the heavy lifting | Fees added $393K |
| A lower FTP charge returned, gave back or clawed back $247K | A lower FTP charge offset $247K |
| Expense ate into, weighed on or dragged down PPNR | Higher expense reduced PPNR by $538K |
| Growth masks or hides a weaker mix | Total deposits grew $41MM, but DDA fell $41MM |
| The pipeline earns its place in the outlook | The outlook includes $2.1MM of pipeline fees expected to close in Q3 |
| No fee gain survives the provision | The $750K provision increase exceeded the $393K fee gain |
| Every new loan pays for that | New C&I loans earn 8 bps less than the loans that paid off |
| Deposit pricing sets the shape of NII | Lower deposit costs added $185K to NII; lower FTP credits reduced it by $282K |
| The numbers tell a story; the data speaks to | State the finding |

The same rule covers anchors, absorbs, answers, belongs to, covers, drives home, gives way, leans on, lands at, owns, remembers, serves, signals, points to, trusts, underscores, highlights, reflects, showcases, outruns, powers, fuels and cushions, when the subject is a number, line, unit or report.

**Fix the sentence, not only the verb.** Swapping "carries" for "anchors" is not a fix. Ask what happened, who or what caused it, and how much it was. Write that, even if the sentence gets longer.

**Exceptions.**

- Accounting and banking terms: carrying value, loss carryforward, held to maturity, held for sale, held for investment, holding company, loans that reprice, deposits that earn a credit, loans that pay a charge.
- People and companies can hold, own, keep and carry: "the customer holds $12MM in CDs".
- Plain statements of no change or duration: "stayed at 3.41%", "the project takes two quarters".
- Direct quotes, account names and source labels.

**Five shapes to check.** These are common in Claude's writing. Rewrite one only when it fails a test above.

| Shape | Do not write | Write |
|---|---|---|
| "X keeps its Y" | Commercial keeps its margin | Commercial margin was 2.42%, unchanged from Q1 |
| "Each X verbs its Y", "Every X verbs a Y" | Each region owns its miss | All four regions were under budget, by $40K to $210K |
| "No X verbs Y" | No branch escapes the runoff | Deposits fell at all 14 branches |
| Ends on "its own" or "its X" | Provision carries its own line | Provision is shown separately, below PPNR |
| Ends on "it", "both", "that" or "them" | Rates fell and volume rose, and NII shows both | Lower rates cost $402K and higher volume added $369K |

Literal uses are fine: "Each branch reports monthly" and "No loans were charged off" need no change.

**Clear references.** If two nouns could fit a pronoun, or the noun is in an earlier sentence, repeat the noun. "That boundary", "the same question" and "the selected one" fail for the same reason. Name the line, unit or period.

**Name who acted.** "Keeps", "stays" and "still has" often leave out a decision. "The plan keeps three open roles" becomes "Retail left three open roles in the plan". If the source does not say who acted, describe the change and do not guess.

**No shorthand nouns.** Do not turn a verb into a noun or drop the unit to save words. "A renewal takes one off the watch list" becomes "Renewing the loan removed one borrower from the watch list".

**Sentence patterns to cut.**

- "Not X, but Y" and "X, not Y" contrasts. "The saving is vacancies, not cost control" becomes "Vacancies saved $276K; higher pay per FTE cost $86K."
- Openers that delay the number: "The story here is", "The key takeaway", "It is worth noting", "Notably", "Beneath the surface", "The real question is".
- Colon reveals, such as "The culprit: deposit mix."
- Trailing "-ing" clauses that restate the number: "reflecting continued momentum", "highlighting expense discipline". Give the cause and its dollars, or stop the sentence.
- Closing lines that sum up in a slogan. End on the action, owner, date or expected amount.
- Three-part lists used for rhythm, and strings of short fragments.
- Em dashes. Use a period, comma or parentheses.

**Empty words.** Cut robust, solid, strong (without a number), healthy, resilient, muted, headwinds, tailwinds, momentum, meaningful, notable, key, landscape, navigate, leverage, underlying strength. Replace them with the amount or cause.

**Keep the meaning.** Changing a verb must not change the claim. Keep every number, sign, comparison and stated uncertainty. If a plain rewrite needs a cause or figure the data does not have, write "driver not identified".

**Final check.** Run the two tests on each sentence, then recheck the numbers against the source.

## Related skills

- `databricks-bank-statement-auditor`: when the package itself needs footing and tie-out first.
- `databricks-bank-financial-analysis`: when the source is PDF packages and the Finance ERP Genie Space.
- `bank-fpa-forecaster`: to roll a variance into a new forecast.
- `bank-peer-comparison`: for sourced peer data.
- `xlsx`, `pptx`, `docx`: for the finished file, when available.

## Application Embedding (Regional Forecasting Module)

These sections govern the skill when embedded as the AI variance agent in the
BankAnalysis review console (`/api/regional-forecast/insights/variance-review`,
Haiku model, Pydantic-validated output).

### Per-unit variance read (Trends tab, RV_02)

Input: one row per business unit with gap percentages of 2026 annualized
actuals vs the prior-cycle plan (loans, deposits, II, IE, NII, fees, expense,
net income), the FTP decomposition (lending margin, deposit franchise at
SOFR + 0.80%), and the inputter's submission comment. For each unit, write one
WHAT+WHY note (≤200 chars) that:

- leads with the number;
- flags incoherence — balances up but NII down (margin compression / beta),
  lending margin and deposit franchise diverging, fee moves contradicting
  their balance drivers;
- reconciles with the inputter comment (confirm or challenge it);
- assigns a flag: `anomaly` (incoherent or >15% unexplained), `watch`
  (material but explainable), `normal`.

Also return one `overall` note naming the systematic cross-unit pattern —
a column lighting up across rows means a shared assumption changed.

### Consolidated executive flash (Consolidation tab, RV_03)

Pyramid structure, conclusion first. `headline` is one assertion sentence with
the company-level number (a takeaway, never a label). `keyPoints` are 3–5
specific drivers with division/unit and number. `anomalies` are incoherent
patterns worth FP&A attention. `outlook` states the FY2027 budget implication.
`decisionsNeeded` are up to three decision-oriented asks. Materiality rules and
the writing style guide above apply verbatim; never narrate immaterial noise.
