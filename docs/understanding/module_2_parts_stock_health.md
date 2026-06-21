# module_2_parts_stock_health.py — What It Does and Why

## Business problem this solves

Dealerships tie up capital in parts inventory while simultaneously running out of the parts they need most. This happens because:
- Parts sit on shelves for months without moving (dead stock) - tying up cash
- Some parts move too slowly to justify automatic reorders (slow-moving)
- High-demand parts aren't ordered enough (under-ordered) causing job delays
- Fast-moving parts hit stockouts just when they're needed most (fast-moving but low stock)

This module analyzes every part in inventory and tells you exactly which ones need your attention and what action to take.

## What goes in

Parts inventory DataFrame with these columns:

| Required Column | Alternatives | Description |
|-----------------|--------------|-------------|
| `part_description` | part_name, part_number_description | Part name/description |
| `current_stock_qty` | current_stock, stock_quantity, quantity_on_hand | Current inventory quantity |

| Optional Column | Purpose |
|-----------------|---------|
| `avg_monthly_issue` | Monthly movement rate (calculated if `total_issued_last_6_months` exists) |
| `stock_age_months` | Age of stock (calculated if `days_since_last_movement` exists) |
| `demand_count` | Demand in next period |
| `reorder_level` | Minimum stock threshold |
| `lead_time_days` | Supplier lead time |
| `stock_value` | Dollar value of current stock |

## What comes out

For each part, the module produces:

| Field | Values | Description |
|-------|--------|-------------|
| `classification` | dead_stock, slow_moving, under_ordered, fast_moving_low_stock, fast_moving_adequate, adequate | Stock health category |
| `recommended_action` | Specific action sentence | What to do about this part |
| `action_priority` | Immediate, This Week, This Month, Monitor | When to act |
| `explanation` | Plain English reason | Why this classification |
| `source_file_name`, `source_sheet_name`, `source_row_number` | Traceability | Where this record came from |

Plus a pattern-level action plan and strategic next steps.

## How the logic works — step by step

1. **Identify dead stock**: Parts with `stock_age_months >= 6` (configurable threshold) have had no movement for 6+ months.

2. **Identify slow-moving**: Parts with `avg_monthly_issue <= 2` (configurable) are moving too slowly to justify automatic reorders.

3. **Identify under-ordered**: Parts where `demand_count > current_stock_qty` risk stockouts and delays.

4. **Identify fast-moving**: Parts with `avg_monthly_issue >= 5` (configurable) are high turnover items that need closer attention.

5. **Check stock adequacy**: For fast-moving parts, check if `current_stock_qty <= reorder_level` (low stock risk).

6. **Generate per-part actions** based on classification:
   - Dead stock: Write-off review with value
   - Slow-moving: Review reorder frequency
   - Under-ordered: Immediate reorder warning
   - Fast-moving low stock: Reorder now
   - Adequate/Fast-moving adequate: Monitor

## How action plans and recommendations are generated

**Record-level (per part)**: Based on classification
- Dead stock: Write-off review - suggest return to supplier or discount
- Slow-moving: Reduce reorder quantity, consider on-demand
- Under-ordered: Immediate reorder to avoid job delays
- Fast-moving low stock: Place order today
- Adequate: Monitor only

**Pattern-level (per module run)**: Aggregated insights
- Total value locked in dead stock
- Count and list of under-ordered parts (stockout risk)
- Top 5 parts by dead stock value (write-off review)
- Top 5 parts at stockout risk (order immediately)

**Strategic (7/30/90 day)**: Capital optimization
- 7 days: Execute critical orders; start write-off process
- 30 days: Adjust reorder levels; clean up slow-moving lists
- 90 days: New ordering policy; dead stock tolerance target

## Where rules are used vs where AI is used

- **Rules-driven (from config/rules.yaml)**:
  - `dead_stock_months: 6` - threshold for dead stock
  - `slow_moving_max_avg_issue_per_month: 2` - slow-moving threshold
  - `fast_moving_min_avg_issue_per_month: 5` - fast-moving threshold
  - `under_ordered_consecutive_months: 2` - consecutive under-ordering flag

- **Deterministic logic**: All classification rules and action generation

- **AI usage**: None in this module - pure business rules

## Assumptions

1. Parts data covers the whole inventory (not just a subset)
2. Stock age is calculated from last movement date
3. All values are in same currency for value calculations
4. Reorder level is the minimum safe stock quantity

## Edge cases

- Missing `avg_monthly_issue`: Calculated from 6-month history if available, otherwise 0
- Missing `stock_value`: Treated as 0 in dead stock value calculation
- Empty dataframes: Returns empty with no errors
- Incomplete data: Best effort classification with available fields

## A worked example

**Raw input:**
```
part_description: "Engine Oil Filter - Toyota"
current_stock_qty: 2
avg_monthly_issue: 8
reorder_level: 5
stock_value: 45.00
```

**Processing:**
- Avg monthly issue (8) >= fast_moving threshold (5) → Fast-moving part
- Current stock (2) <= reorder level (5) → Low stock
- Classification: fast_moving_low_stock

**Output:**
```
classification: fast_moving_low_stock
recommended_action: "Reorder now. Engine Oil Filter - Toyota is fast-moving but stock is below safe level. Place order today to avoid stockout."
action_priority: Immediate
explanation: "Engine Oil Filter - Toyota is fast-moving but at risk of stockout."
```

---

## What to say about this in a business discussion

"This module is about your parts inventory working for you, not against you. We identify four problem types:

1. **Dead stock** - parts gathering dust for 6+ months. These tie up your capital and should be returned, sold off, or written off.
2. **Slow-moving** - parts that sell 2 or fewer units per month. Probably shouldn't be on automatic reorder.
3. **Under-ordered** - you need more than you have. This causes job delays and angry customers.
4. **Fast-moving low stock** - popular parts running dangerously low. Reorder today or face stockouts.

We rank them by the money at risk and give you specific actions. For example: 'Engine Oil Filter - Toyota: reorder now because it's fast-moving but only 2 in stock and reorder level is 5.'

The result is an action plan that frees up capital while preventing the parts shortages that delay jobs and lose revenue."

**Example for presentation**: "Your inventory has $23,000 locked in dead stock and 15 parts at immediate stockout risk. The top dead stock item is brake pads from a discontinued model - worth $1,200 and hasn't moved in 8 months. We recommend reordering the 8 fast-moving understocked parts this week, and starting the write-off process for dead stock immediately."