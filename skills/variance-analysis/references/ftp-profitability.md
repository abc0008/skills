# Funds Transfer Pricing and Internal Profitability

## How it works

Treasury runs a funding center. It credits units that bring in funds and charges units that use them, normally at a rate matched to the life of the instrument when it was booked.

| | Unit earns | Funding center earns |
|---|---|---|
| Loan at 6.75%, FTP charge 4.30% | 2.45% loan spread | receives 4.30% |
| Deposit at 1.90%, FTP credit 3.70% | 1.80% deposit spread | pays 3.70% |

Treasury therefore manages interest-rate risk, and business units are measured on spreads they can influence.

`Sum of entity FTP-adjusted NII + funding center = consolidated NII`

In the funding center line, "net FTP" is charges received less credits paid. Treasury's own securities and wholesale funding also belong there.

## What to establish before writing

| Question | Why it matters |
|---|---|
| Curve and base (swap curve, FHLB advances, brokered CD, blended) | Sets the level of every spread |
| Matched maturity or pooled rate | A pooled rate moves the whole book at once; matched maturity moves only new and repriced balances |
| Assumed life of non-maturity deposits | Long tenors smooth the credit and lag the market |
| Add-ons: liquidity premium, prepayment option, commitment cost | Can shift spread without any customer action |
| Treatment of equity and noninterest-bearing funds | Decides who gets the benefit of free funds |
| Date and scope of the last methodology change | Must be isolated from performance |

The 2016 interagency guidance on FTP is addressed to institutions of $250 billion or more. Its principles (allocate by funding and contingent liquidity risk, keep the framework consistent and transparent, govern it, and build it into pricing and performance measures) are still a useful reference for a regional bank: [Federal Reserve text](https://www.federalreserve.gov/frrs/guidance/interagency-guidance-on-funds-transfer-pricing-related-to-funding-and-contingent-liquidity-risks.htm).

## Reading an FTP variance

| Pattern | Likely explanation | How to report it |
|---|---|---|
| Loan spread flat, yield and charge both down | Floating book repriced with the market | No performance change |
| Loan spread down on new volume | Priced thinner, or shorter-lived mix | Pricing discipline question |
| Deposit spread down, customer cost flat | Transfer credit fell | FTP rate effect, outside the unit's control |
| Deposit spread down, credit flat | Paid up to keep or win balances | Controllable; test against retention |
| Every unit moves the same way in one month | Curve or methodology change | Isolate as methodology and restate |
| Units improve, consolidated NII does not | Income moved from the funding center | Say that the bank did not gain |

With matched-maturity FTP, a fixed-rate loan keeps the charge set at origination. If the FTP rate on a fixed-rate book moves, look for payoffs, new production or a re-tenoring, not market rates.

## Profitability waterfall

```
  FTP-adjusted NII
+ Non-interest income            (own revenue; shared credits shown separately)
= Total revenue
- Direct expense
= Controllable contribution      <- judge the manager here
- Allocated expense              (operations, technology, corporate)
= Pre-provision net revenue
- Credit cost                    (provision, or expected loss through the cycle)
- Taxes
= Net income
- Capital charge                 (allocated capital x cost of capital)
= Economic profit

RAROC = risk-adjusted net income / allocated capital
```

RAROC normally uses **expected loss**, while the P&L uses the **CECL provision**. A growing LOB can post a poor quarter on provision because reserves are booked at origination, and still have a sound RAROC. Name the measure used, and never compare one unit's RAROC with another's ROE. Some banks add a credit for earnings on allocated capital; state whether it is included.

## Internal mechanics that distort variances

- **Dual or shadow credit.** Treasury management fees may be credited to both the banker's LOB and the product group. Useful for incentives, double counted in a sum. Eliminate it, and show the elimination.
- **Earnings credit rate (ECR).** Commercial DDA customers offset fees with balances. A higher ECR lowers fee income while the deposit still earns its FTP credit. Read fees and deposit spread together.
- **Allocations.** Split the change into the size of the cost pool, the unit's share of the driver, and the method. Only the driver share is partly the unit's doing.
- **Account and officer moves.** A relationship moved between markets creates equal and opposite variances. Net them and restate.
- **Participations and referrals.** Check which unit holds the balance, the fee and the credit cost.
- **Standard-cost residuals.** Unit cost times volume leaves an unallocated residual in a corporate center. Include it in the tie-out.

## Commentary rules

1. State the basis in the header: "FTP-adjusted, matched maturity, methodology as of [date]".
2. Give the customer-rate and FTP-rate effects separately.
3. Do not credit or blame a unit for the FTP-rate effect, but show it, because it still changes the unit's result against budget.
4. When presenting to the bank's leadership, end with the consolidated effect.
