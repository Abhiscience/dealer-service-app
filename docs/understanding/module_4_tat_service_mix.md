# module_4_tat_service_mix.py — What It Does and Why

## Business problem this solves

Dealers promise customers their cars will be ready in 2 hours, same day, or next day — but the workshop doesn't keep those promises. When delivery times are missed:

- Customers get frustrated and give poor CSI/NPS scores
- Repeat customers lose trust and may not return
- Service types develop chronic delay patterns (always running late)
- The whole service operation looks unreliable

This module identifies which service types consistently miss their delivery promises, which advisors have the worst track records, and which jobs need immediate customer outreach to save the relationship.

## What goes in

Job cards DataFrame with TAT (Turn-Around-Time) data:

| Column | Required | Description |
|--------|----------|-------------|
| `job_card_id` | Recommended | Unique job reference |
| `service_type` | Recommended | Type of service (oil change, tire rotation, etc.) |
| `service_category` | Alternative | Alternative to service_type |
| `promised_hours` | Optional | Promised completion time (hours) |
| `actual_hours` | Optional | Actual completion time (hours) |
| `promised_completion_date` | Alternative | Date-based promise (alternative to hours) |
| `actual_completion_date` | Alternative | Actual date completed |
| `advisor_name` | Optional | Service advisor name |
| `customer_id` | Optional | Customer identifier |
| `is_repeat_visit` | Optional | True if customer visited before |

## What comes out

For each delayed job:

| Field | Values | Description |
|-------|--------|-------------|
| `tat_status` | red_repeat, red_delay, amber_delay, chronic_pattern, on_time | TAT classification |
| `recommended_action` | Specific action sentence | Who to call, what to log, by when |
| `action_priority` | Immediate, This Week, This Month, Monitor | When to act |
| `explanation` | Why this classification | Plain English reason |
| `delay_hours` | Numeric | Hours by which job was late |
| Traceability | - | source_file_name, source_sheet_name, source_row_number |

Plus a pattern-level action plan and strategic next steps.

## How the logic works — step by step

1. **Identify promised vs actual time**: Look for columns indicating promised and actual completion times. Can use hours or calculate from dates.

2. **Calculate delay**: `delay_hours = actual_hours - promised_hours` (capped at 0 for early completions).

3. **Classify TAT status** in priority order:
   - **Red repeat**: Delayed + repeat customer = highest risk
   - **Red delay**: Any delay over threshold = immediate action
   - **Chronic pattern**: Service category with >20% delay rate = process issue
   - **Amber delay**: Minor delay (between 0 and threshold) = monitor
   - **On time**: No delay

4. **Calculate category delay rates**: For each service type, compute what % of jobs are delayed.

5. **Generate per-job actions** based on status and available context (advisor name, repeat status, etc.).

6. **Aggregate pattern insights**: Service categories by delay frequency, advisors with worst records, chronic categories, peak delay periods.

## How action plans and recommendations are generated

**Record-level (per job)**: Based on TAT status
- Red repeat: URGENT customer call needed - repeat customer with delay
- Red delay: Advisor must contact customer with logging requirement
- Chronic pattern: Process review needed for entire service category
- Amber delay: Monitor - confirm customer satisfaction

**Pattern-level (per module run)**: Systemic analysis
- Service categories ranked by delay frequency
- Advisors with highest Red TAT rate
- Chronic delay categories (>20% threshold)
- Peak delay periods (if date data available)

**Strategic (7/30/90 day)**: Customer experience improvement
- 7 days: Call all Red-TAT customers; log outcomes
- 30 days: Review and adjust promised delivery times for chronic categories
- 90 days: Redesign workshop flow; set TAT compliance targets

## Where rules are used vs where AI is used

- **Rules-driven (from config/rules.yaml)**:
  - `amber_delay_hours: 2` - threshold for amber status
  - `red_delay_hours: 2` - threshold for red status
  - `chronic_delay_rate: 0.20` - 20% delay rate = chronic pattern

- **Deterministic logic**: All classification rules, action templates

- **AI usage**: None in this module - pure business rules

## Assumptions

1. Promised delivery times are recorded in system (hours or dates)
2. "Late" means actual > promised (early completions don't count as delays)
3. Service type/category is consistently tagged
4. Repeat visits are identifiable

## Edge cases

- Missing promised/actual hours: Calculate from dates if available
- Missing delay data: Treated as on-time
- Empty dataframes: Returns empty results
- All jobs on-time: No flagged records returned

## A worked example

**Raw input:**
```
job_card_id: RO-54321
customer_id: CUST-9876
advisor_name: "Sarah Jones"
service_type: "Oil Change"
promised_hours: 1
actual_hours: 4
is_repeat_visit: true
```

**Processing:**
- delay_hours = 4 - 1 = 3 hours
- is_repeat_visit = true
- 3 >= 2 (red_delay_hours) → Status: red_repeat

**Output:**
```
tat_status: red_repeat
recommended_action: "URGENT: RO RO-54321 is a repeat visit with 3h delay. Customer CUST-9876 has experienced back-to-back service failures. Call customer proactively before they complain."
action_priority: Immediate
explanation: "Repeat customer experienced 3h delay — high risk of escalation."
delay_hours: 3
```

---

## What to say about this in a business discussion

"This module is your delivery promise auditor. Every time you tell a customer 'your car will be ready in 1 hour' but it takes 4, that's a broken promise — and we flag it.

We rank problems by severity: repeat customers with delays are RED ALERT - call them before they complain. Any delay over the threshold means the advisor needs to reach out. If a whole service type (like oil changes) is always running late, that's a PROCESS problem, not a people problem.

The action plan is brutally practical: call every unhappy customer this week, then figure out why your chronic categories are always late. By quarter-end, you should have redesigned the workshop flow for those problem service types and set a TAT compliance target."

**Example for presentation**: "Oil changes and tire rotations have chronic delay patterns - 25% and 22% of jobs run late. Customer CUST-9876 is a repeat visitor whose oil change was 3 hours late - RED flag. Call Sarah Jones now to contact them, and review why oil changes keep missing the 1-hour window."