# Domain context

Sources: a voice note from Bruce and Meera, and Bruce's reply to our questions.

## The business
- Finance cares about delivered orders only.
- Cancelled orders earn nothing.
- Swiggy and Zomato take a commission.
- Commission is a separate discussion and is not part of this report.

## Orders
- Do not count cancelled orders.
- The app sends an order when the customer places it.
- The app sends the order again if anything changes, such as a later cancellation.
- So the same order can appear several times.
- The copy with the newest "loaded at" time is the real one.
- Two copies of the same order never have the same "loaded at" time.
- When the network drops, the app sometimes sends exactly the same thing twice. This is a known issue.
- Orders sometimes arrive a day or two late.
- The "loaded at" time is when the order reached the database.
- The business date is when the customer actually ordered.
- An order placed at 1 AM belongs to the day before.
- Always report on the business date, never on the date part of the order time.
- The "loaded at" time and the business date are different things.

## Money
- All money in the system is in paise.
- Finance wants rupees: divide paise by 100.
- Revenue for this report is food sales.
- Food sales = the line amounts of delivered orders added up, before any discount.
- Revenue is not what the customer paid.
- The delivery fee, platform fee and packing charge are not food sales.
- Every order has a platform fee of 7 rupees and a packing charge of 15 rupees (22 rupees together).
- Some orders also have a small order fee of 35 rupees, which is not food sales.
- Some orders have a tip, which is not food sales.
- Discounts are split between Eat Good and the channel.
- The discount split belongs to the margin report, not this one.
- A line with no amount is junk.
- A line with a quantity of zero or less is junk.
- Junk lines must not just be deleted.
- Keep junk lines aside, with the reason each one was thrown out.
- Finance audits the lines kept aside.

## Kitchens
- Kitchens close at 2 AM.
- The kitchens list comes from the business's own spreadsheet.
- People type the city by hand, so spellings vary (for example "Bombay" and "BLR").
- The proper city names are the four in the cities table.
- Reports must show only those four city names.

## Menu
- Items are sometimes taken off the menu.
- Old orders still point to removed items.
- Money from those orders still counts.
- Do not drop order lines because their item is no longer on the menu.
- Show a removed item as "Unknown item".

## Working assumptions (not confirmed by the business)
- The unknown item has category Unknown and menu line Unknown.
- A city spelling that cannot be matched to the four cities makes the silver check fail and is shown to me.
- When a line is rejected, the other good lines of that order are kept and counted.
- For the 19 orders dated the same day although placed before 2 AM, keep the source business_date.

## Open questions
1. What category (and menu line) should reports show for an "Unknown item"?
2. What should happen to a city spelling that cannot be matched to one of the four?
3. For Bruce: 19 orders placed between 01:35 and 01:59 are dated the same day, although an order placed before 2 AM should belong to the day before. Which is right?
