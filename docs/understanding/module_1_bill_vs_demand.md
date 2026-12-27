# module_1_bill_vs_demand.py — What It Does and Why

## Business problem this solves

Dealerships lose significant revenue when repairs are documented as "demanded" in job cards but never make it onto the final invoice. This happens because:
- Advisors forget to add demanded items
- Parts are used but not billed
- Service technicians perform work that isn't captured in billing
- Manual data entry errors between demand capture and billing

This module identifies every instance where money should have been billed but wasn't, calculates the leakage amount, and tells the dealer manager exactly what to do about each case.

## What goes in

The module expects two sources of data:
1. **Demand DataFrame**: Contains records of repairs/services that were demanded/requested
   - Required: `demand_description` (or similar) - text description of demanded repair
   - Required: `demand_amount` - the expected value of the demand
   - Optional: `advisor_name` - who captured the demand
   - Optional: `job_card_id` - reference number for traceability

2. **Billing DataFrame**: Contains records of what was actually billed
   - Required: `billing_item_description` (or similar) - text description of billed item
   - Required: `billed_amount` - actual amount billed
   - Optional: `job_card_id` - to match with demand records

## What comes out

For each demanded-but-unbilled repair, the module produces:

| Field | Description |
|-------|-------------|
| repair_category | Normalized repair type for grouping |
| leakage_amount | Money lost (demand - billed) |
| leakage_severity | minor/medium/major classification |
| recommended_action | Specific sentence: who to contact, what to do, by when |
| action_priority | Immediate / This Week / Monitor |
| explanation | Plain English reason for the flag |
| source_file_name, source_sheet_name, source_row_number | Full traceability |

Plus a pattern-level action plan and strategic next steps.

## How the logic works — step by step

1. **Normalize repair descriptions**: Convert text to lowercase, remove special characters, standardize spacing so "Oil Change", "oil-change", and "OIL CHANGE" all match as the same thing.

2. **Match demand to billing**: If the billed amount is on the same row, use it. Otherwise find the bill with the same job card and repair. Repeated lines are paired one to one.

3. **Calculate leakage**: Calculate `demand_amount - billed_amount`. If there is no matching bill, the full demand amount is leakage. The leakage rate is total leakage divided by total demanded value.

4. **Classify severity** using config/rules.yaml thresholds:
   - Minor: <$200
   - Medium: $200-$800
   - Major: >$800

5. **Detect chronic patterns**: If a repair category appears in >10% of jobs (the chronic_leakage_rate), flag it as a systemic problem.

6. **Generate per-record actions** based on severity and whether an advisor is identified.

7. **Aggregate pattern-level insights**: Top leakage categories, problem advisors, chronic categories, total recoverable revenue.

## How action plans and recommendations are generated

**Record-level (per flagged repair)**: Based on severity and advisor availability
- Major + advisor: Immediate contact required with specific recovery path
- Major + no advisor: Escalation to workshop manager
- Medium: Weekly review flag
- Minor: Logging for periodic review
- Chronic category: Process review escalation

**Pattern-level (per module run)**: Ranked by impact
- Top 3 leakage categories by total dollars lost
- Top 3 advisors by leakage frequency (if data available)
- Chronic categories flag (systemic issues)
- Total recoverable revenue estimate

**Strategic (7/30/90 day)**: Leadership focus areas
- 7 days: Immediate recovery actions on major cases
- 30 days: Process improvements and advisor coaching
- 90 days: Systematic tracking and KPI targets

## Where rules are used vs where AI is used

- **Rules-driven (from config/rules.yaml)**: All thresholds for severity classification and chronic detection
- **Deterministic logic**: Matching, normalization, leakage calculation
- **AI usage**: None in this module - pure business rules. Future versions may use LLMs for more sophisticated text matching.

## Assumptions

1. Demand and billing records come from systems that can be joined (same dealership, same time period)
2. Leakages have no billed_amount (they're unbilled), not partial billing - if partial billing exists, calculate difference
3. Job cards are the atomic unit - one demand per job card
4. All amounts are in same currency (no conversion needed)

## Edge cases

- Missing demand_amount: Treated as $0 leakage
- Missing billed_amount: Treated as fully unbilled (full demand amount is leakage)
- Empty dataframes: Returns empty result with warning
- No matching columns found: Raises ValueError with clear message

## A worked example

**Raw input (demand):**
```
job_card_id: RO-12345
demand_description: "Oil Change and Filter"
demand_amount: 150.00
advisor_name: "John Smith"
```

**Raw input (billing):**
```
(No matching entry)
```

**Processing:**
- Normalized key: "oil_change_and_filter"
- Match check: Not in billed set → Flagged
- Leakage: $150.00 (full amount, nothing billed)
- Severity: minor (<$200 threshold)

**Output:**
```
repair_category: oil_change_and_filter
leakage_amount: 150.00
leakage_severity: minor
recommended_action: "Flag for advisor review in next daily briefing. Oil change and filter partially billed on RO RO-12345. Leakage: $150.00."
action_priority: This Week
explanation: "oil_change_and_filter was demanded but not fully billed. Leakage amount: $150.00."
```

---

## What to say about this in a business discussion

"This module finds the money you're leaving on the table — repairs you agreed to do but never billed the customer for. Every time it happens, we calculate exactly how much was lost and tell you which advisor to talk to, or if you need to escalate to management. 

We rank problems by dollar value: major leaks over $800 get immediate attention, medium leaks $200-800 go to weekly review, and we even spot systemic issues where certain repair types are chronically under-billed.

The result is a prioritized list of recovery actions and a plan to fix the root cause — whether that's better advisor training, process checkpoints, or systematic tracking."

**Example for presentation**: "Last month, we found $12,400 in recoverable revenue across 47 job cards. 5 advisors were responsible for 40% of that leakage. We recommend immediate recovery on the 8 major cases, then process review for oil changes and tire repairs which show chronic under-billing patterns."