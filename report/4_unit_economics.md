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

City matters and the hour doesn’t. Riders cost ₹58 in every night hour, so margin before store cost stays between ₹48.20 and ₹49.24 from midnight to 4 AM.

**Margin per order since launch, by hour band and city**

| Hour band | Bengaluru | Mumbai | Gurugram | Hyderabad |
|---|---|---|---|---|
| Night, 00 to 04 | −₹1.77 | −₹9.41 | −₹50.65 | −₹52.14 |
| Morning, 06 to 12 | ₹97.70 | ₹97.62 | ₹98.12 | ₹96.94 |
| Afternoon, 12 to 18 | ₹98.93 | ₹97.93 | ₹98.86 | ₹97.84 |
| Evening, 18 to 22 | ₹97.02 | ₹98.07 | ₹98.25 | ₹98.24 |
| Late, 22 to 24 | ₹88.85 | ₹90.41 | ₹90.26 | ₹91.37 |

By day, the four cities are within about ₹3 of each other in every band. At night they spread by ₹50, and nearly all of that is store cost shared over too few orders.

### One order, worked by hand

Order `O0166081`, Hyderabad, 28 September. GMV ₹428.27, no discount, ₹25 fee.

22% × ₹428.27 = ₹94.22. Add the ₹25 fee, take off ₹58 for the rider and ₹7 for packaging: **₹54.22**. Its store had 21 orders that night, so its share of the ₹2,300 is ₹109.52. The margin is **−₹55.30**.

### What if everyone paid the fee?

The control group already pays ₹25 and was picked at random, so scaling it up shows what happens if everyone pays. There is a tempting shortcut that gives the wrong answer. Filter to the control group, and Mumbai shows +₹4.31 an order. Mumbai wouldn’t earn that. Those orders share each store’s ₹2,300 with free-delivery orders, and some of those orders disappear once everyone pays. Counted properly, Mumbai comes to −₹0.74 an order.

### Six stores, and four on trial

<!-- chart:bridge -->

Charging everyone is worth ₹2.63 lakh every 8 weeks. Keeping 6 of the 16 stores is worth another ₹6.40 lakh, if 80% of a closed store’s orders move to the next one. Together that is **₹9.03 lakh** (95% range 8.69 to 9.38), from −₹6.32 lakh to +₹2.72 lakh.

The 80% is an assumption, because no store has closed yet. This is the 8-week result in ₹ lakh for different shares:

| Night stores, everyone paying ₹25 | None move | 50% move | 80% move | All move |
|---|---|---|---|---|
| **The 6 we keep** | +0.52 | +1.89 | **+2.72** | +3.27 |
| All 8 in Bengaluru and Mumbai | +0.69 | +0.69 | +0.69 | +0.69 |
| 10: the 6 plus the 4 on trial | −1.67 | +1.19 | +2.90 | +4.05 |

Here is Bengaluru by hand. It keeps 3 of 4 stores and 80% of the closed one’s orders, which is (3 + 0.8) ÷ 4 = 95% of its orders. 42.64 orders × 4 stores × 56 nights × 95% × ₹61.83 a paid order, minus 3 stores × 56 nights × ₹2,300, is **+₹1.75 lakh**.

Ten stores need 29% of orders to move to break even, and 74% to beat six. So the last four go on trial for four weeks. At worst that costs ₹1.09 lakh, and the first 8 weeks end at −₹0.57 lakh.

### Why orders should move

- **Customers don’t belong to a store.** Their next night order comes from the same one 25.1% of the time. With four stores, chance gives 25.0%.
- **Distance leaves no trace.** If some stores were nearer to a customer, deliveries from the same store would take more similar times. They don’t. The test does notice a planted gap of half a minute.
- **Busy stores aren’t slower.** 79.7% of orders arrived on time in the quietest fifth of store-hours, and 81.1% in the busiest.

### The NIGHT15 code

Nearly one night order in five (18%) used the discount code NIGHT15, worth about ₹60 each time. Those baskets were no bigger: ₹472 against ₹476 without it. In 8 weeks the code cost ₹0.70 lakh as the brief costs discounts, and ₹3.18 lakh if Zippto pays all of it.

Nobody has tested it, so I don’t count any saving in the plan. The test is cheap: switch the code off for a random half of night customers. With everyone paying ₹25, stopping pays unless more than about 1 in 5 of those orders are lost.

### Does the answer survive harsher costing?

<!-- chart:stress -->

At 80%, the 6 stores make money in seven of the eight costings. With refunds, all discounts and dearer stores together they lose ₹1.78 lakh. The improvement is sturdier: whatever share moves, they stay at least ₹5.1 lakh ahead of today in all eight.

**All of this needs the closed stores’ cost to stop.** The plan counts ₹12.88 lakh saved in 8 weeks, ₹2,300 a night for each of the 10 stores it closes. Rent or a fixed shift might carry on. At 80%, 79% of it must stop for the 6 stores to break even, and 50% to beat keeping all 16 open at ₹25.
