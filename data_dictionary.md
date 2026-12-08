# Data dictionary: eatgood_drop1.db

Source: `data/eatgood_drop1.db`, read with Python `sqlite3` in read-only mode.

**How to read this**
- **Type** is the type declared in the database.
- **?** means the data does not show the meaning. Confirm it with the business before relying on it.
- The database declares **no foreign keys**. Links below were found by matching values.
- Only `channels`, `cities`, `kitchens` and `menu_items` have a declared primary key (PK).

| Table | Rows | One row is |
|---|---:|---|
| `channels` | 3 | one sales channel |
| `cities` | 4 | one city |
| `kitchens` | 75 | one kitchen |
| `menu_items` | 399 | one menu item |
| `orders` | 343,986 | one copy of an order (342,616 different orders; 1,370 appear twice) |
| `order_lines` | 864,535 | one menu item within one order |

---

## channels (3 rows)
One row is one sales channel.

| Column | Type | What the data shows |
|---|---|---|
| `channel_id` | INTEGER, PK | 1, 2, 3 |
| `channel_name` | TEXT | `app`, `swiggy`, `zomato` |
| `commission_pct` | REAL | 0.0 (app), 0.21 (swiggy), 0.22 (zomato). Looks like a fraction (0.21 = 21%)? What it is charged on? |

## cities (4 rows)
One row is one city.

| Column | Type | What the data shows |
|---|---|---|
| `city_id` | INTEGER, PK | 1, 4, 5, 6. Why 2 and 3 are missing? |
| `city_name` | TEXT | Mumbai, Bengaluru, Chennai, Hyderabad |
| `region` | TEXT | `West` (Mumbai), `South` (the other three) |

## kitchens (75 rows)
One row is one kitchen.

| Column | Type | What the data shows |
|---|---|---|
| `kitchen_id` | INTEGER, PK | 1000 to 1177, with gaps |
| `city` | TEXT | City as text, not `city_id`. 12 spellings (list below) |
| `location_type` | TEXT | `dense_residential`, `suburban`, `it_corridor`, `emerging`, `business_district`, `student` |
| `capacity_tier` | TEXT | `small`, `standard`, `large`. What size each means? |
| `opened_date` | TEXT | 2023-04-01 to 2026-07-20. 19 kitchens share 2023-04-01: a real date or a default? |
| `serves_fresh` | INTEGER | 0 or 1. Kitchens with 0 have no `fresh` menu line sales |

City spellings in `city` (some have a trailing space, shown inside the quotes):
`Mumbai`, `mumbai`, `Bombay`, `Bengaluru`, `Bangalore`, `bangalore `, `BLR`, `Chennai`, `chennai `, `Hyderabad`, `hyderabad`, `HYD`

## menu_items (399 rows)
One row is one menu item.

| Column | Type | What the data shows |
|---|---|---|
| `item_id` | INTEGER, PK | 5000 to 5399. **5216 is missing** |
| `item_name` | TEXT | Dish name, different on every row |
| `menu_line` | TEXT | `core` or `fresh` |
| `category` | TEXT | `biryani`, `breads`, `desserts`, `indo_chinese`, `north_indian`, `protein_bowl`, `salad`, `smoothie`, `soup`, `wrap` |
| `price_rupees` | REAL | 59 to 359, in rupees. Current price or list price? |
| `is_veg` | INTEGER | 0 or 1. 1 = vegetarian? |

## orders (343,986 rows)
One row is one copy of an order. `order_id` is **not unique**: 1,370 orders appear twice.
The two copies are the same in every column except `_loaded_at`.

| Column | Type | What the data shows |
|---|---|---|
| `order_id` | INTEGER | Order number. Links to `order_lines.order_id` |
| `business_date` | TEXT | 2026-08-01 to 2026-10-31, time always 00:00:00. Usually the date of `order_ts`; for 15,336 rows (all between 00:00 and 01:59) it is the day before. Cut-off rule? |
| `order_ts` | TEXT | Date and time, presumably when the order was placed? Time zone? |
| `customer_id` | INTEGER | 118,544 different values. There is no customer table |
| `kitchen_id` | INTEGER | Links to `kitchens`. Every value matches |
| `channel_id` | INTEGER | Links to `channels`. Every value matches |
| `order_status` | TEXT | `delivered` or `cancelled`. Cancelled rows still carry amounts: should they count? |
| `food_value_paise` | INTEGER | In paise (100 paise = 1 rupee). Equals the sum of the order's line amounts, except in 1,152 orders (see notes) |
| `discount_paise` | INTEGER | In paise, 0 or more. Who pays the discount? |
| `delivery_fee_paise` | INTEGER | In paise, 0 to 7,600 |
| `customer_outlay_paise` | INTEGER | In paise. The amount the customer paid? It never equals food − discount + delivery fee: there is always an extra amount (most often 2,200). What is the extra? |
| `_loaded_at` | TEXT | Date and time, 0.05 to about 151 hours after `order_ts`. When the row was loaded? |

## order_lines (864,535 rows)
One row is one menu item within one order. The pair `order_id` + `item_id` is unique.

| Column | Type | What the data shows |
|---|---|---|
| `order_id` | INTEGER | Links to `orders`. Every value matches, and every order has lines |
| `item_id` | INTEGER | Links to `menu_items`, except **5216** (3,290 lines) |
| `quantity` | INTEGER | -2 to 4, mostly 1. 284 lines are negative: refunds or corrections? |
| `unit_price_paise` | INTEGER | In paise. An item has 2 to 4 different prices, often not equal to `price_rupees`. Why? |
| `line_amount_paise` | INTEGER | In paise. Equals `quantity` × `unit_price_paise` wherever filled. **Empty in 871 rows** |
| `_loaded_at` | TEXT | Date and time. When the row was loaded? |

---

## Things to settle before cleaning
1. **Repeated orders:** 1,370 `order_id`s appear twice in `orders`. Their lines are not repeated line for line (`order_id` + `item_id` stays unique).
2. **City spellings:** 12 spellings for 4 cities.
3. **Missing menu item:** 5216 is sold but not in `menu_items`.
4. **Empty line amounts:** 871 rows.
5. **Negative quantities:** 284 rows.
6. **Order totals:** each of the 1,152 orders whose `food_value_paise` differs from its line total has an empty or a negative line.
7. **Money units:** `menu_items` is in rupees; `orders` and `order_lines` are in paise.
