# Kirana10: where the margin went

Analysis for the Hack4Hack Analytics Challenge 2026, Round 1. Six raw CSVs in, one answer sheet,
one cost bridge and one dashboard out. Every number in the answer sheet and in the dashboard is
computed by the code here from the raw CSVs. Nothing is typed in by hand.

**Dashboard:** open `index.html` (GitHub Pages serves it), or run it locally. It needs no server and
no account; `chart.umd.min.js` sits beside it so it works offline.

## The finding

Contribution margin per delivered order went from **+₹18.13 in September to −₹69.92 in November**,
a fall of ₹88.05 per order, while GMV grew 82% from April to November. 92% of that fall is one
discount code: FEST50 ran 96,277 orders, 0.8% of them were a customer's true first order, and the
code lost ₹120.51 per order, ₹1.16 crore in total. Outside the coupon months the business still
loses ₹10.19 per order, so the campaign made an existing problem worse rather than creating it.

## Files

| file | what it does |
| --- | --- |
| `prep.py` | loads the six CSVs, cleans them, and holds the per-order cost model. Set `KIRANA_DATA` to point at the dataset folder. |
| `analysis.py` | computes the ten answers into `answers.json`. |
| `charts.py` | writes the seven static figures to `figs/`. |
| `build_dashboard.py` | writes `index.html`, the interactive dashboard, from `answers.json`. |
| `answers.json` | the computed answers, including the monthly series and the city table. |
| `index.html` | the dashboard itself. Static, no build step. |

Run order: `python3 prep.py` (sanity check), `python3 analysis.py`, `python3 charts.py`,
`python3 build_dashboard.py`.

The dataset is not included here. It is the challenge's own file, distributed to registered teams.

## Traps in the data, and how they are handled

These were found before answering anything, and each one changes at least one answer:

1. **2,886 duplicate rows.** Dropped on the order key, keeping the first occurrence.
2. **240 QA accounts with 2,532 orders, plus store S000** with 1,774 orders, all QA, where the only
   coupon used is TESTFREE. Excluded from every commercial figure; the QA flag alone would have
   missed the store.
3. **A city that changed units mid-period.** Pune's P01 to P03 stores report paise from 15 September
   2026 and rupees before that. Converted, not averaged.
4. **Timestamps in two time zones.** Order times are IST, the app session log is UTC. Grouped on IST
   and normalised the session log before any month or day comparison.
5. **`app_sessions` comes from a different system** with its own user id space, so it is joined on
   the user key and never on order id.
6. **A refund ring.** Four rider accounts, 126 customer accounts, ₹20,64,098 of refunds, which is
   58% of all refund rupees. Flagged, and reported separately from the ordinary refund rate.

## Honest limits

- The cost model uses the unit economics given in the brief. Fixed costs are not allocated per order,
  so this is contribution margin, not profit.
- Lateness is measured from the promised window in the orders table; where that is missing the
  delivery timestamp is used and the row is counted separately.
- The city conversion comparison holds the app version fixed within each city, because the mix shift
  between cities explains the platform-level fall on its own.
