# Report Templates and Worked Example

Pick one layout and drop the rows that do not apply. Every report opens with this header:

```
Entity: [ ]   Period: [ ]   Comparisons: [ ]   Units: $000s
Basis: FTP-adjusted | Gross      FTP methodology as of: [ ]
Budget / forecast version: [name, date locked]
Benchmark: Illustrative (mock) | [source, period]
Tie-outs: all passed | exceptions: [ ]
```

## 1. LOB or market performance review

```
HEADLINE   One sentence: contribution, F/(U), the main reason, the outlook.

                          Actual  Prior  F/(U)   %   Budget  F/(U)   %   PY  F/(U)  %
Loan spread NII
Deposit spread NII
FTP-adjusted NII
Non-interest income
Total revenue
  Compensation
  Occupancy and equipment
  Other direct expense
Direct expense
Controllable contribution
Allocated expense
Provision / credit cost
Pre-tax contribution

KEY METRICS   Avg loans, avg deposits, loan spread, deposit spread, NIB share,
              efficiency ratio, NCO %, FTEs
              Columns: actual, prior, budget, industry median, position in range

DRIVERS       Three to five items: what, why, so what, now what
VERDICT       vs prior | vs plan | vs industry, then the overall read
OUTLOOK       Full-year forecast, risks and opportunities in dollars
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
SCORECARD    NII, NIM, fees, expense, PPNR, provision: actual, F/(U) prior, F/(U) budget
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

Built from `assets/sample_nii.csv` and `assets/sample_lines.csv`. The bank, the figures and the business causes are fictional. Q2 (91 days) against Q1 (90 days), $000s.

```bash
python scripts/variance_engine.py nii assets/sample_nii.csv --days-cur 91 --days-cmp 90
python scripts/variance_engine.py lines assets/sample_lines.csv --by lob,rollup,gl_line --vs budget,prior_quarter
```

**Pre-tax contribution**

| | Q1 | Q2 | F/(U) | % |
|---|---|---|---|---|
| Commercial | 15,260 | 13,655 | (1,605) | -10.5% |
| Retail | 10,162 | 10,319 | 157 | 1.5% |
| Funding center, net FTP | (508) | (206) | 301 | n/m |
| **Total in this sample** | **24,914** | **23,768** | **(1,147)** | **-4.6%** |

**FTP-adjusted NII attribution**

| | Q1 | Days | Growth | Mix | Customer rate | FTP rate | Q2 |
|---|---|---|---|---|---|---|---|
| Commercial | 18,890 | 210 | 282 | (257) | (407) | 57 | 18,775 |
| Retail | 12,525 | 139 | 234 | (176) | 200 | (281) | 12,642 |

### Commentary as it should read

**Headline.** Pre-tax contribution fell $1.1MM (4.6%) from Q1. Commercial provision and swap income account for $1.4MM of decline, partly offset by Retail fees and the funding center.

**Commercial provision, $750K unfavorable to Q1 and $650K to budget.** Driver not identified in the GL extract. Credit administration should confirm how much is loan growth and how much is risk migration before the outlook is changed.

**Commercial swap income, $630K unfavorable to Q1 and $440K to budget.** Q1 was the higher quarter, and this line is lumpy. Compare trailing four quarters and the pipeline before calling it timing.

**Commercial NII, $115K unfavorable to Q1, or $325K before the extra day.** Noninterest-bearing DDA averaged $40MM lower, costing $361K. C&I balances grew $60MM and added $369K, but yields fell 13 bps, costing $402K, of which a lower FTP charge returned $247K. Growth was positive; mix gave most of it back because DDA carries the widest spread.

**Retail NII, $117K favorable to Q1.** Lower deposit costs added $185K, but the FTP credit on deposits fell by more, $282K. The branches priced well; the transfer rate moved against them.

**Retail fraud and operational losses, $130K unfavorable to budget.** Small in dollars but 72% over plan and up $115K from Q1. Pull the transactions to see whether this is one event or several.

**Funding center, $301K favorable.** Net FTP paid out to the business units fell. This offsets part of the units' result and is not business-line performance.

### Verdict

| Metric | Q2 | vs Q1 | Illustrative benchmark median | Read |
|---|---|---|---|---|
| C&I loan spread | 2.42% | Down 5 bps | 2.35% | Slipping, still better than median |
| Commercial interest-bearing deposit spread | 0.90% | Down 7 bps | 1.00% | Worse on both; cost fell 3 bps but the FTP credit fell 10 |
| Commercial NIB share of deposits | 38% | Down from 41% | 36% | Slipping, still better than median |
| Retail deposit spread, all deposits | 1.75% | Down 6 bps | 1.90% | Worse on both; mostly the FTP credit |

Overall, on prior period and budget alone: Commercial is behind and needs answers on provision and DDA. Retail is slightly ahead of Q1. The benchmark column uses mock figures and does not drive this conclusion. The sample has no NII budget, so NII is judged on the prior quarter only.
