## Unit economics

**A night order loses ₹21.52. A day order makes ₹97.17.** Margin is 22% of (GMV − discount) plus the delivery fee, minus the rider, ₹7 of packaging and, at night, the store’s ₹2,300. Refunds aren’t deducted, because the brief’s formula leaves them out.

<!-- bills -->

A night basket is about ₹100 smaller, so its goods earn ₹22 less. The rider costs ₹23 more. The night store adds ₹70 to every order.

### Night orders make money until the store bill arrives

A night order earns ₹48.71 before store cost. A store costs ₹2,300 a night however many orders it gets, so it needs 47 orders to pay for itself. The average store gets 33.

<!-- chart:breakeven -->

| City | Orders per store per night | Margin before store cost | Store cost per order | Margin per order |
|---|---|---|---|---|
| Bengaluru | 45.0 | ₹49.39 | ₹51.16 | −₹1.77 |
| Mumbai | 40.1 | ₹48.01 | ₹57.42 | −₹9.41 |
| Gurugram | 23.4 | ₹47.68 | ₹98.34 | −₹50.65 |
| Hyderabad | 22.6 | ₹49.65 | ₹101.80 | −₹52.14 |

| Hour band | Orders | Average order value | Margin per order |
|---|---|---|---|
| Night, 00 to 04 | 29,343 | ₹475.08 | **−₹21.52** |
| Morning, 06 to 12 | 30,545 | ₹573.51 | ₹97.61 |
| Afternoon, 12 to 18 | 49,634 | ₹577.25 | ₹98.42 |
| Evening, 18 to 22 | 49,548 | ₹574.40 | ₹97.77 |
| Late, 22 to 24 | 14,656 | ₹575.48 | ₹90.02 |

City matters and the hour doesn’t. Riders cost ₹58 in every night hour, so margin before store cost stays between ₹48.20 and ₹49.24 from midnight to 4 AM. The full table by hour band and city is in `outputs/answer_table.md`.

### One order, worked by hand

Order `O0166081`, Hyderabad, 28 September. GMV ₹428.27, no discount, ₹25 fee.

22% × ₹428.27 = ₹94.22. Add the ₹25 fee, take off ₹58 for the rider and ₹7 for packaging: **₹54.22**. Its store had 21 orders that night, so its share of the ₹2,300 is ₹109.52. The margin is **−₹55.30**.

### What if everyone paid the fee?

The control group already pays ₹25 and was picked at random, so scaling it up shows what happens if everyone pays. There is a tempting shortcut that gives the wrong answer. Filter to the control group, and Mumbai shows +₹4.31 an order. Mumbai wouldn’t earn that. Those orders share each store’s ₹2,300 with free-delivery orders, and some of those orders disappear once everyone pays. Counted properly, Mumbai comes to −₹0.74 an order.

<!-- chart:bridge -->

Charging everyone is worth ₹2.63 lakh every 8 weeks. Stopping two cities is worth ₹4.37 lakh. Together that is **₹7.01 lakh** (95% range 6.65 to 7.36).

### Does the answer survive harsher costing?

<!-- chart:stress -->

The plan itself lands close to zero, so harsher costing can push it below break-even. The improvement is much sturdier. Under eight costings, the plan stays between ₹4.8 lakh and ₹10.4 lakh ahead of today.
