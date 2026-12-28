# NII and Rate/Volume Attribution

## Inputs

For each entity and product, in both periods: average daily balance, interest dollars, FTP dollars, and days. Derive rates from dollars; published rates are rounded and will not tie.

`rate = interest / (average balance x days / year basis)`

## Formulas

`0` is the comparison period, `1` the current period, `B` the average balance, `a` = days / year basis, and `m` the margin that applies to the view:

| View | Asset margin | Liability margin |
|---|---|---|
| Gross (consolidated, GAAP) | yield | -(cost) |
| FTP-adjusted (LOB, branch, product) | yield - FTP charge | FTP credit - cost |

| Effect | Formula |
|---|---|
| Days | B0 x m0 x (a1 - a0) |
| Volume | (B1 - B0) x m0 x a1 |
| Customer rate | B1 x (change in yield, or minus change in cost) x a1 |
| FTP rate | B1 x (minus change in charge, or change in credit) x a1 |

These sum to the change in NII. The rate-times-volume cross term is included in the rate effects because they use B1. The alternatives are `--joint proportional`, which spreads it by the absolute size of each effect, and `--joint separate`. Pick one and keep it across periods.

**Growth and mix.** Within assets, and separately within liabilities:

- Growth = change in total balance x average m0 x a1
- Mix = volume effect - growth

Negative mix with positive growth means balances were added in thinner products.

**New and exited products** have no rate in one period, so the script treats their whole change as volume. Interest on a zero average balance (late recoveries, for example) must be reported outside the table; the script stops on it.

## Which view to use

A $10MM loan at 7.00% with a 4.50% FTP charge adds $700K a year to gross interest income but $250K to the line of business. Valuing LOB growth at the gross yield overstates it almost threefold. Use spread for any entity below the bank.

Noninterest-bearing deposits show nothing in a gross table but are often the largest value in an FTP table. When DDA leaves, the cost is the lost transfer credit.

## Traps

- **Day count.** Remove it before calling a MoM or QoQ trend. Most commercial loans accrue on actual/360 and most mortgages on 30/360. The script applies actual days to every row, so a 30/360 product shows an offsetting days and rate effect: combine the two for those rows, or run them separately with `--days-cur 30 --days-cmp 30`.
- **YTD.** Weight monthly average balances by days. A split computed on YTD averages will not equal the sum of twelve monthly splits. Use YTD averages and say so.
- **Leap years.** Set `--year-cur` or `--year-cmp` to 366 where the bank's convention does.
- **Tax-equivalent basis.** Do not mix FTE and non-FTE yields between periods.
- **Nonaccruals.** An interest reversal looks like a yield decline. Show it as credit-driven.
- **Loan fees, prepayment penalties and purchase accretion.** Show them apart from coupon yield; they are not run-rate.
- **Hedges.** Report swap income or cost on its own line unless the bank assigns it to products.

## NIM attribution in bps

Let `E` be average earning assets and `w = B / E`. Each product's contribution to NIM changes by:

`w1 x r1 - w0 x r0 = w1 x (r1 - r0) + (w1 - w0) x r0`

(rates negative for funding). The first term is rate, the second is mix. The terms sum exactly to the change in NIM. NIM can fall while NII rises; when it does, say whether the growth cleared the bank's return hurdle.

## Splitting the rate effect

Against budget or forecast:

- **Curve:** (actual index - assumed index) x share of the book that reprices x balance x time. Not controllable.
- **Spread or beta:** the rest. Controllable pricing.

Over a rate cycle:

- **Deposit beta** = change in deposit cost / change in the policy rate, measured from a named start date. Show interest-bearing and total deposit beta.
- **Loan beta** uses the same calculation on yields.
- **Fixed-rate repricing:** compare new-production yield with roll-off yield. Multiply that gap by the volume rolling over to estimate the effect on future NII.

## Questions to ask of the result

1. Is the volume effect from new production, higher utilization or slower payoffs?
2. Did the average move, or only the period-end balance? The difference is next period's NII.
3. Did deposit growth come from rate-paid money, and at what marginal cost including repriced existing balances?
4. Did wider spreads or weaker credit cause the yield gain?
