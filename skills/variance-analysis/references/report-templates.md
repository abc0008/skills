# Report Templates and Worked Example

Pick one layout and drop the rows that do not apply. Every report opens with this header:

```
Entity: [ ]   Period: [ ]   Comparisons: [ ]   Units: $000s
Basis: FTP-adjusted | Gross      FTP methodology as of: [ ]
Budget / forecast version: [name, date locked]
Benchmark: Illustrative (mock) | [source, period]
Tie-outs: all passed | exceptions: [ ]
```

## 1. Performance narrative (bank, LOB, region, market or branch)

Keep this order. See "Narrative order" in `SKILL.md`.

```
HEADLINE   One sentence: PPNR, F/(U), the main reason, the outlook.

PART 1. BALANCE SHEET HIGHLIGHTS
  LOANS
  1. Outstandings (average, period-end) and commitments: actual, F/(U) or change
     vs prior, budget, PY; funded share
  2. Yield | FTP charge | spread: actual and change in bps
  3. Production vs runoff
       Balances:     beginning | production | existing, net | runoff | other | ending
       Commitments:  beginning | new | expired or paid off | ending
       Rates:        new yield, FTP, spread | runoff yield, FTP, spread | gap in bps
  DEPOSITS     The same three steps. Show noninterest-bearing separately.
  EFFECT ON NII   The two or three highlights that explain the NII change

PART 2. INCOME STATEMENT
                          Actual  Prior  F/(U)   %   Budget  F/(U)   %   PY  F/(U)  %
  FTP-adjusted NII
  Non-interest revenue
  Total revenue
  Non-interest expense
  PPNR

  4. PPNR                   The bridge: NII + non-interest revenue + expense
  5. FTP-ADJUSTED NII       Days, volume, mix, customer rate, FTP rate; each tied to Part 1
  6. NON-INTEREST REVENUE   By rollup, then the lines and entities that moved
  7. EXPENSE                By rollup, then the lines and entities that moved

  +-- HEADCOUNT AND HIRING ------------------------------------------+
  |  FTE: beginning, hires, departures, transfers, ending; vs budget |
  |  Salary variance: FTE effect, pay-rate effect                    |
  |  Producers: hired, lost, open; expected production               |
  |  Next: start dates and run-rate effect                           |
  +------------------------------------------------------------------+

CREDIT COST AND PRE-TAX    PPNR, provision, pre-tax contribution
VERDICT                    vs prior | vs plan | vs industry, then the overall read
OUTLOOK                    Full-year forecast, risks and opportunities in dollars
```

## 2. NII attribution

```
Comparison-period NII                    $
  Days
  Volume: growth
  Volume: mix
  Customer rate: loans
  Customer rate: deposits
  FTP rate                               (entity view only)
  One-time: fees, reversals, accretion   (remove from the effects above)
Current-period NII                       $
```

Follow with the product table from the script and the reconciliation to consolidated NII.

## 3. Entity heat table

```
Region / Market / Branch | NII F/(U) | Fees F/(U) | Expense F/(U) | Contribution F/(U) | % of plan | Main driver
```

Sort by contribution F/(U). Add one line on concentration: "[n] of [N] unfavorable; the top three explain [x]%".

## 4. YTD and full-year outlook

```
          CY YTD | PY YTD | F/(U) | YTD budget | F/(U) | FY forecast | FY budget | F/(U)
Of the YTD variance to budget:  timing $ | one-time $ | run-rate $ | methodology $
Needed per remaining month to reach budget: $      Average per month YTD: $
```

## 5. Executive flash

```
HEADLINE     One sentence with the number
BALANCES     Loans, commitments, deposits: change, production vs runoff, spread
PPNR         Actual, F/(U) prior, F/(U) budget
  NII        One line, tied to the balance sheet
  FEES       One line
  EXPENSE    One line
  PEOPLE     FTE vs budget, hires, open producer roles
CREDIT       Provision, NCOs
THREE THINGS Each one sentence with dollars and an action
DECISIONS    Ask, owner, date
```

## 6. Trend and anomalies

Show 5 quarters or 13 months. Flag a point that is more than two standard deviations from its trailing 12-month mean, moves against its seasonal pattern, or sets a 24-month high or low. For each flag, give the finding, the evidence and whether action is needed. Adjust NII for day count first.

## 7. Forecast accuracy

```
Line | Actual | Forecast -1 | Forecast -2 | Forecast -3 | Budget | MAPE (12 mo) | Bias (12 mo)
```

Persistent bias in one direction is an assumption problem; say which assumption.

---

## Worked example

Built from the four sample files in `assets/`. The bank, the figures and the business causes are fictional. Q2 (91 days) against Q1 (90 days). Budget comparisons cover fees, expense and salary only, because the sample has no NII or balance budget.

```bash
python scripts/variance_engine.py balances assets/sample_balances.csv
python scripts/variance_engine.py nii assets/sample_nii.csv --days-cur 91 --days-cmp 90
python scripts/variance_engine.py lines assets/sample_lines.csv --by lob,rollup,gl_line --vs budget,prior_quarter
python scripts/variance_engine.py headcount assets/sample_headcount.csv
```

**Headline.** PPNR was $25.6MM, down $397K (1.5%) from Q1. Lower swap income and higher expense exceeded a $301K gain in the funding center. Provision rose $750K, so pre-tax contribution fell $1.1MM.

### Part 1. Balance sheet highlights

#### Loans

**Outstandings and commitments.** Loans ended Q2 at $3,031MM, up $46MM (1.5%). C&I added $52MM and CRE fell $24MM. Commitments rose $28MM to $4,488MM, with C&I up $70MM and CRE down $50MM. The funded share edged up from 53.1% to 53.6%.

**Rates and FTP** (average balances).

| | Yield | vs Q1 | FTP charge | vs Q1 | Spread | vs Q1 |
|---|---|---|---|---|---|---|
| C&I | 6.72% | -13 bps | 4.30% | -8 bps | 2.42% | -5 bps |
| CRE | 6.31% | -3 bps | 4.22% | -2 bps | 2.09% | -1 bp |
| Residential mortgage | 4.92% | +6 bps | 3.55% | +3 bps | 1.37% | +3 bps |
| Home equity and consumer | 7.65% | -13 bps | 4.25% | -8 bps | 3.40% | -5 bps |

**Production against runoff.**

| $MM | Production | Existing, net | Runoff | Other | Net change | New spread | Runoff spread | Gap |
|---|---|---|---|---|---|---|---|---|
| C&I | 78 | 21 | (45) | (2) | 52 | 2.38% | 2.46% | -8 bps |
| CRE | 24 | 9 | (57) | 0 | (24) | 2.20% | 2.04% | +16 bps |
| Residential mortgage | 26 | 0 | (16) | 0 | 10 | 1.95% | 1.30% | +65 bps |
| Home equity and consumer | 17 | 4 | (13) | 0 | 8 | 3.35% | 3.50% | -15 bps |

C&I production was 1.7 times runoff, and new commitments of $165MM exceeded the $95MM that expired or paid off. The spread on new C&I loans was 8 bps lower than on the loans that paid off. The spread on new CRE loans was 16 bps higher than on the CRE loans that paid off, but CRE production was only 0.4 times runoff.

#### Deposits

**Outstandings.** Deposits ended at $3,331MM, up $41MM (1.2%), but the mix weakened. Commercial noninterest-bearing DDA fell $41MM and savings fell $30MM, while CDs rose $56MM and Commercial interest-bearing rose $50MM.

**Rates and FTP** (average balances).

| | Cost | vs Q1 | FTP credit | vs Q1 | Spread | vs Q1 |
|---|---|---|---|---|---|---|
| Commercial DDA | 0.00% | 0 bps | 3.60% | -2 bps | 3.60% | -2 bps |
| Commercial interest-bearing | 2.95% | -3 bps | 3.85% | -10 bps | 0.90% | -7 bps |
| Retail DDA | 0.00% | 0 bps | 3.60% | -2 bps | 3.60% | -2 bps |
| Savings and money market | 1.92% | -3 bps | 3.70% | -5 bps | 1.78% | -2 bps |
| CDs | 3.72% | -8 bps | 4.05% | -10 bps | 0.33% | -2 bps |

**Production against runoff.**

| $MM | Production | Existing, net | Runoff | Net change | New spread | Runoff spread | Gap |
|---|---|---|---|---|---|---|---|
| Commercial DDA | 14 | (38) | (17) | (41) | 3.58% | 3.62% | -4 bps |
| Commercial interest-bearing | 42 | 28 | (20) | 50 | 0.70% | 1.00% | -30 bps |
| Retail DDA | 12 | 3 | (9) | 6 | 3.58% | 3.62% | -4 bps |
| Savings and money market | 36 | (38) | (28) | (30) | 1.22% | 1.85% | -63 bps |
| CDs | 118 | 0 | (62) | 56 | 0.30% | 0.30% | 0 bps |

Most of the Commercial DDA decline, $38MM of $41MM, came from accounts that stayed open. Commercial interest-bearing accounts took in $28MM from existing customers in the same quarter, which is consistent with balances moving into paid accounts; confirm at the customer level. New savings balances cost 2.40%, against 1.85% for the balances that left.

**Effect on NII:** the main causes were the DDA outflow, C&I growth at lower yields, and lower FTP credits on deposits.

### Part 2. Income statement

#### PPNR

| $000s | Q1 | Q2 | F/(U) | % |
|---|---|---|---|---|
| Commercial | 16,360 | 15,505 | (855) | -5.2% |
| Retail | 10,162 | 10,319 | 157 | 1.5% |
| Funding center, net FTP | (508) | (206) | 301 | n/m |
| **PPNR** | **26,015** | **25,618** | **(397)** | **-1.5%** |

| Bridge, $000s | Commercial | Retail | Funding center | Total |
|---|---|---|---|---|
| FTP-adjusted NII | (115) | 117 | 301 | 303 |
| Non-interest revenue | (555) | 393 | 0 | (162) |
| Expense | (185) | (353) | 0 | (538) |
| **PPNR F/(U)** | **(855)** | **157** | **301** | **(397)** |

Expense is the largest piece of the decline. Swap income is the largest single line.

#### FTP-adjusted NII

| $000s | Q1 | Days | Growth | Mix | Customer rate | FTP rate | Q2 |
|---|---|---|---|---|---|---|---|
| Commercial | 18,890 | 210 | 282 | (257) | (407) | 57 | 18,775 |
| Retail | 12,525 | 139 | 234 | (176) | 200 | (281) | 12,642 |

**Commercial, $115K unfavorable, or $325K before the extra day.** The DDA outflow cost $361K, because those balances earned a 3.62% spread. C&I growth added $369K, but the 13 bp yield decline cost $402K. A lower FTP charge offset $247K of that cost. DDA ended the quarter at $500MM, below its $520MM average, so average DDA will fall again in Q3 unless balances recover.

**Retail, $117K favorable.** Lower savings and CD costs added $185K, but lower FTP credits on deposits reduced NII by $282K. CD growth added only $52K, because CDs earn a 0.33% spread.

**Funding center, $301K favorable.** Net FTP paid to the business units fell. This is not business-line performance.

#### Non-interest revenue

**Commercial, $555K unfavorable to Q1 and $370K to budget.** Swap income was $630K below Q1 and $440K below budget. Swap income varies widely from quarter to quarter; compare trailing four quarters and the pipeline before calling it timing. Treasury management fees rose $75K and beat budget by $70K.

**Retail, $393K favorable to Q1 and $120K to budget.** Mortgage banking rose $250K and beat budget by $160K, and card income rose $120K. Service charges missed budget by $80K (4.6%).

#### Expense

Expense rose $538K (4.3%) from Q1 and was $193K over budget.

- **Incentives, $205K unfavorable to Q1 and $155K to budget.** Accruals rose in both units while Commercial revenue fell. Check attainment assumptions.
- **Fraud and operational losses, $115K unfavorable to Q1 and $130K to budget** (72% over). Pull the transactions to see whether this is one event or several.
- **Occupancy, $98K unfavorable to both.** Harbor explains $88K of the budget miss. Driver not identified in the extract.
- **Salaries, $120K unfavorable to Q1 but $190K favorable to budget.** See the callout.

> **Headcount and hiring**
>
> | | Beginning | Hires | Departures | Ending | Open roles | Average vs budget |
> |---|---|---|---|---|---|---|
> | Commercial producers | 73 | 4 | (2) | 75 | 3 | -4 |
> | Commercial support | 112 | 3 | (3) | 112 | 1 | 0 |
> | Retail producers | 45 | 1 | (3) | 43 | 5 | -4 |
> | Retail support | 203 | 9 | (8) | 204 | 2 | +1 |
> | **Total** | **433** | **17** | **(16)** | **434** | **11** | **-7** |
>
> - **Vacancies saved $276K against budget.** Higher pay per FTE cost $86K, for a net saving of $190K.
> - **All of the net shortfall is in producers.** Average producer FTE was 8 below budget; support was 1 above.
> - **Retail lost three producers and hired one.** Five roles are open. Ask how much deposit and mortgage production the plan assumed from them.
> - **Commercial added two net producers.** Look for the effect in C&I commitments over their ramp period.
> - **Next:** start dates for the 11 open roles are not in the sample. Get them before updating the expense forecast.

### Credit cost and pre-tax

| $000s | Q1 | Q2 | F/(U) | % |
|---|---|---|---|---|
| PPNR | 26,015 | 25,618 | (397) | -1.5% |
| Provision | (1,100) | (1,850) | (750) | -68.2% |
| **Pre-tax contribution** | **24,914** | **23,768** | **(1,147)** | **-4.6%** |

Provision was also $650K over budget. Driver not identified in the GL extract. Credit administration should separate loan growth from risk migration before the outlook is changed.

### Verdict

| Metric | Q2 | vs Q1 | Illustrative benchmark median | Read |
|---|---|---|---|---|
| C&I loan spread | 2.42% | Down 5 bps | 2.35% | Slipping, still better than median |
| Commercial interest-bearing deposit spread | 0.90% | Down 7 bps | 1.00% | Worse on both; cost fell 3 bps but the FTP credit fell 10 |
| Commercial NIB share of deposits | 38% | Down from 41% | 36% | Slipping, still better than median |
| Retail deposit spread, all deposits | 1.75% | Down 6 bps | 1.90% | Worse on both; mostly the FTP credit |

Overall, on prior period and budget alone: Commercial is behind; ask what caused the provision increase and the DDA outflow. Retail is slightly ahead of Q1. The benchmark column uses mock figures and was not used for this conclusion. The sample has no NII budget, so NII is judged on the prior quarter only.
