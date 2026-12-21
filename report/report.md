# Zippto Night Owl: should we keep midnight to 4 AM delivery?

## CFO memo

## Answers to the 12 questions

## Data quality

**340,249 raw rows became 316,981 delivered orders.** Six problems were fixed, and the data itself proves each fix. Every count below comes from `pipeline/dq.py` (saved in `outputs/dq.json`) and the comparison from `pipeline/verify.py` (saved in `outputs/skip_fix.json`).

| Step | Rows removed | Rows left |
|---|---|---|
| Raw rows | | 340,249 |
| Keep one row per order ID | 3,702 duplicates | 336,547 |
| Remove test orders | 900 | 335,647 |
| Move refund rows onto their orders | 10,005 | 325,642 |
| Leave out cancelled orders | 8,661 | **316,981 delivered** |

Each step counts what is left after the one before. That is why the table shows 900 test orders and 8,661 cancelled orders, while the issue table below shows the raw counts: 917 and 8,793.

### The six issues

| Issue | Raw rows | Fix | Proof |
|---|---|---|---|
| Duplicates | 3,702 (1,133 exact, 2,569 near) | Keep one row per order ID | Once city and time are fixed, every copy agrees with the first row: 0 of 3,702 differ. |
| City spellings | 102,359 rows, 9 spellings | Map to the 4 city names | Every order's city now matches its store's city. No spelling is left unmapped. |
| UTC timestamps | 102,224 | Add 330 minutes (5 h 30 min) | 1,547 orders were logged by both systems. Every pair is exactly 330 minutes apart. |
| Refund rows | 10,128 (10,005 unique) | Join to the order on its ID | Each refund is exactly 6 hours after its order. All link to a delivered order, and none is larger than the order. |
| Test orders | 917 | Remove | All from customer `C_TEST_QA`, each with GMV ₹1. The smallest real order is ₹53.51. |
| Cancelled orders | 8,793 | Leave out | The questions ask for delivered orders. No cancelled row has a delivery time. |

The 9 spellings were Bombay and mumbai (Mumbai), "bengaluru " with a trailing space, Bangalore and BLR (Bengaluru), Gurgaon and gurugram (Gurugram), "hyderabad " and Hyd (Hyderabad).

### Three cleaning decisions

**Duplicates are matched on order ID, not on the whole row.** Only 1,133 copies are identical. The other 2,569 differ because the city is spelled another way, or because both the app and the old point-of-sale system (`legacy_pos`) logged the same order. Removing only identical rows would leave 2,413 extra delivered orders. Duplicates were removed before test orders. The other order gives 3,685, because 17 of the test rows were themselves duplicates.

**How we know the app's times are already in IST.** Every row stamped in UTC (ending in `Z`) comes from `legacy_pos`. No app row does. For the 1,547 orders logged by both systems, the app's time is always exactly 5 hours 30 minutes later, which is the gap between UTC and India. So the app records IST and only the old system needs the fix. Two more signs confirm it. After the fix, no order falls between 4 and 6 AM, when every store is shut, and no night order appears before nights launched on 28 September. Without the fix, 8,714 orders would sit in those shut hours and 3,438 night orders would come before launch.

**Refunds are joined on the order ID, never on time.** A refund row (`<order_id>-R`) is stamped 6 hours after its order. Matched by its own time, a 1 AM night refund would count as a 7 AM day refund, and an 8 PM day refund would land at 2 AM. The night refund rate would read 3.71% instead of 2.72%.

### Checked and found clean

- **Missing values:** none in delivered orders. Blanks appear only in the promo code (no promo used) and in the delivery time of cancelled and refund rows.
- **Unknown stores, riders or customers:** none. Every ID is in its master list, apart from the test customer.
- **Orders before the customer signed up:** none.
- **Discounts above 15% of GMV or ₹75:** none in real orders, allowing one paisa for rounding.
- **Night orders at stores not open at night:** none.
- **Store-nights with no orders:** none. All 896 store-nights (16 stores × 56 nights) had at least one order, so the ₹2,300 store cost is always spread over real orders.
- **Customers in both experiment groups:** none.

### What each fix changes

`pipeline/verify.py` rebuilds every answer in pandas, without SQL, and then skips one fix at a time. The answers it moves most:

| Fix skipped | Answer | Correct | With the fix skipped |
|---|---|---|---|
| UTC fix | Night repeat rate (Q8) | 85.72% | 58.29% |
| UTC fix | Night margin per order (Q6) | −₹21.52 | −₹34.19 |
| UTC fix | Night share of orders (Q3) | 16.89% | 13.73% |
| UTC fix | Free-delivery lift (Q12) | 14.85% | 13.59% |
| Duplicates matched on order ID | Delivered orders (Q1) | 316,981 | 319,394 |
| Test orders removed | Delivered orders (Q1) | 316,981 | 317,851 |
| Refunds joined on order ID | Night refund rate (Q9) | 2.72% | 3.71% |
| Cancelled orders left out | Night on-time (Q5) | 80.31% | 77.02% |

The UTC fix matters most. About 30% of rows came from the old system. Without the fix, a 1 AM order from that system looks like a 7:30 PM order the evening before. Night orders seem fewer, so repeat customers look like one-time customers and each night order seems to carry more store cost.

## Unit economics

## Experiment

## Bonus analysis

## AI judgment
