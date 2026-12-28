# Balance Sheet Highlights: Outstandings, Commitments, Production and Runoff

This section opens the report because it supplies the "why" for FTP-adjusted NII. Cover loans, then deposits, each in this order:

1. **Outstandings and commitments:** the levels and the change.
2. **Rates and FTP:** yield or cost, transfer rate and spread.
3. **Production against runoff** for both of the above: what came in and went out, and at what rate and spread.

```bash
python scripts/variance_engine.py balances balances.csv
```

Layout is in `assets/sample_balances.csv`: one row per entity and product, for one period. Run it again on the comparison period to say whether production and runoff rose or fell. The script lists any rollforward that does not foot at the top, and leaves the figures as supplied.

## Production, runoff and line draws are inputs

These figures are supplied by the bank's production and loan or deposit systems. Report them; do not derive them.

- **Line draws are not production.** They stay in "Existing, net".
- Never back into production, runoff or draws from the change in balances, and never plug one to make a rollforward foot.
- If a figure was not supplied, say "not provided" and ask for it. The net change in balances can still be reported. The script needs every balance column, so leave that product out of the file and list it as missing. Do not enter zero.
- If supplied figures do not foot to the ending balance, show the difference as an exception and name the source to check.

## Rollforward

`Ending = beginning + production + existing, net - runoff + other`

| Column | Loans | Deposits |
|---|---|---|
| Production | Funded balance of new loans and leases | Opening balances in new accounts |
| Existing, net | Line draws less paydowns, construction draws | Net flows in accounts already open |
| Runoff | Payoffs, maturities, scheduled amortization | Closed accounts, matured CDs not renewed |
| Other | Charge-offs, sales, transfers, acquired balances | Transfers, acquired balances |

The columns describe what each supplied figure should contain. If the source treats renewals or amortization differently, note it; do not reclassify the amounts.

- **Average and period-end.** Show both. The period-end change shows the latest direction; the average drives this period's NII. A period-end balance above the average raises next period's NII.
- **Production / runoff** above 1.0x means new business exceeded attrition, before flows in existing accounts. Growth that depends on line draws is less durable than growth from production.
- **Deposits.** The existing-account line often matters most: balances can drain with no account lost. Separate that from closed relationships, because the response differs.

## Commitments

`Ending = beginning + new commitments - expired, reduced or paid off`

- State whether commitments are total (funded and unfunded) or unfunded only. The script expects total.
- Funded share = outstandings / total commitments. For revolving lines alone, this is utilization.
- Split loan growth into new commitments and higher usage of existing ones.
- New commitments that have not funded are future outstandings; falling commitments with rising usage can be a sign of borrower stress.
- Add the pipeline when available: approved not closed, and closed not funded.

## Rates and FTP on production and runoff

| Measure | Loans | Deposits |
|---|---|---|
| New spread | New yield less FTP charge on new loans | FTP credit on new deposits less new cost |
| Runoff spread | The same, on balances that left | The same, on balances that left |
| Spread gap, bps | New spread less runoff spread | New spread less runoff spread |

- Compare **spreads** as well as rates. A new loan at a lower yield can earn the same spread if FTP fell too.
- "Annual spread NII, production less runoff" is a run-rate: production balance times its spread, less runoff balance times its spread. It leaves out flows in existing accounts and repricing, and is not this period's NII change.
- Weight rates by balance. Name any single large loan or deposit that moves the average.
- Label a promotional or exception-priced deposit, with the date the rate expires.

## Handing off to FTP-adjusted NII

End the section with one line per major driver that the NII section will pick up:

| Balance sheet finding | NII effect it explains |
|---|---|
| Average balance change | Volume |
| Growth in thinner or richer products | Mix |
| New and runoff yield or cost, index resets, repricing | Customer rate |
| New and runoff FTP, curve moves | FTP rate |
| Late-quarter production or runoff | Next period's volume |

If a balance sheet highlight has no matching NII effect, or an NII effect has no matching highlight, find out why before publishing.
