# GL Rollups and Entity Views

Use the bank's own chart of accounts and hierarchy when available. The rollups below are a default; map unmatched accounts to "Other" and list them.

## Non-interest income

| Rollup | Typical GL lines | Driver math | Usual causes |
|---|---|---|---|
| Deposit service charges | Maintenance, NSF/overdraft, analysis fees | Accounts x fee per account x (1 - waiver rate) | Policy changes, waivers, ECR |
| Card and interchange | Debit, credit, merchant, network incentives | Transactions x average ticket x net rate | Spend, Durbin cap status, annual incentive payments |
| Treasury management | ACH, wire, lockbox, positive pay | Clients x services x price, less ECR offset | New clients, repricing, ECR |
| Mortgage banking | Gain on sale, servicing, MSR marks | Saleable locks x margin, plus servicing | Rates, season; keep MSR marks apart |
| Wealth and trust | Asset-based, brokerage, insurance | Average AUM x fee rate | Market move and net flows, shown separately |
| Swap and capital markets | Swap fees, syndications, FX | Deals x average fee | Lumpy; compare on trailing four quarters |
| Loan-related fees | Unused, letter of credit, late fees | Commitments x fee rate | Confirm not already in loan yield |
| BOLI | Cash surrender value, death benefits | Balance x crediting rate | Death benefits are one-time |
| Securities and asset gains | Securities, OREO, fixed assets | Transaction list | Exclude from core |

## Operating expense

| Rollup | Typical GL lines | Driver math | Usual causes |
|---|---|---|---|
| Salaries | Base, overtime, contract labor, deferred origination costs | Average FTE x average salary x pay days | Vacancies, merit date, contractors covering vacancies |
| Incentives and commissions | Bonus accrual, commissions, stock compensation | Attainment x target, or production x rate | Accrual true-ups, mortgage volume |
| Benefits and payroll taxes | Medical, 401(k), FICA | FTE x cost per FTE | Q1 tax reset, medical claims |
| Occupancy and equipment | Rent, depreciation, maintenance, utilities | Sites x cost per site | Openings, closures, storm repairs |
| Technology and data processing | Core processor, software, cloud | Contracts, accounts, users | Renewals, go-live dates, end of capitalization |
| Professional services | Legal, audit, consulting | Engagement list | Remediation, projects, recoveries |
| Marketing and business development | Advertising, promotions, sponsorships | Campaign calendar | Timing, account bonuses |
| FDIC and regulatory | Assessments, exam fees | Assessment base x rate | Growth, rate factors, special assessments |
| Fraud and operational losses | Check and card fraud, settlements | Incident count x severity | Often a few events; look for them |
| Amortization of intangibles | Core deposit intangible | Schedule | Mergers; exclude from core |
| Allocated expense | Shared services | Pool x driver share | See `ftp-profitability.md` |

**Notes**

- Loan origination costs deferred under ASC 310-20 reduce salary expense. When production falls, salary expense rises with no hiring.
- Split compensation into FTE, rate and other:
  - FTE effect = change in average FTE x prior cost per FTE
  - Rate effect = current average FTE x change in cost per FTE
- Expense tied to revenue (commissions, mortgage incentives) is not a cost problem when revenue beat by more. Show the pair together.
- Efficiency ratio = non-interest expense / (NII + non-interest income). State whether amortization, merger items, securities gains and tax-equivalent adjustments are included. For an LOB, use FTP-adjusted NII, and say whether allocations are in.
- Operating leverage = revenue growth % - expense growth %.

## Headcount and hiring

The callout answers four questions: how many people, at what cost, doing what, and what comes next.

| Measure | Formula |
|---|---|
| Ending FTE | Beginning + hires - departures + transfers |
| Vacancy | Budgeted FTE - actual FTE, on the same date |
| FTE effect on salary | Change in average FTE x comparison cost per FTE |
| Pay-rate effect | The rest of the salary change: merit, new-hire pay, role mix, overtime |
| Turnover, annualized | Departures / average FTE x (12 / months) |
| Producer ramp | Months from hire to budgeted production |

- Use **average** FTE for expense and **ending** FTE for run-rate.
- Split producers (bankers, mortgage officers, advisors) from support. An unfilled producer role saves salary now and costs production later, so give both sides.
- Add contractors who cover vacancies, or the saving is overstated.
- Show signing bonuses, severance and recruiting fees as one-time.
- Put a date and dollar amount on the hiring plan: "three producers start in Q3, adding about $X a quarter".
- Tie new producers to pipeline and production in the balance sheet section.

## Entity views

The same dollars can be viewed two ways:

```
LOB view:        Bank > Line of business > Sub-segment > Cost center
Geography view:  Bank > Region > Market > Branch > Cost center
```

Pick the primary view from the audience. Show the other only as a cross-cut (a matrix of LOB by region), with totals that agree. Wealth, mortgage and commercial bankers who sit in a branch usually belong to their LOB; confirm whether the geography view includes them.

### Drill path

1. Bank total by rollup: which lines have the largest variances?
2. Those lines by entity: which units caused the variances?
3. The largest entities by GL line, then by transaction, only until the cause is clear.
4. Roll the finding back up to one sentence at the bank level.

### Comparing entities fairly

- Rank by dollar effect for importance and by percent of plan for performance. Small branches top any percent list.
- Normalize: deposits per branch, revenue per FTE, expense to average deposits, spread instead of dollars.
- Separate same-store results from openings, closures, consolidations and transfers.
- Report concentration: how many entities were unfavorable, and what share the top three explain.
- A new branch is judged against its opening case, not a mature peer.

### Timing or permanent

| Class | Test | Full-year effect |
|---|---|---|
| Timing | A named event reverses it in a named month | None |
| One-time | Not expected again within the year | The amount itself |
| Run-rate | Continues without action | Monthly amount x remaining months, plus YTD |
| Methodology | FTP, allocation, mapping or organization change | Zero for the bank; restate the entity |
