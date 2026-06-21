# module_3_accidental_productivity.py — What It Does and Why

## Business problem this solves

Bodyshops promise to turn vehicles around fast, but delays happen due to:
- Waiting for parts that weren't pre-ordered
- Waiting for insurance approvals
- Rework due to quality issues
- Bays sitting idle because jobs aren't flowing through efficiently

These "accidental" jobs (insurance repairs, collision fixes) have the highest revenue potential but also the most complexity. When bay time converts poorly to billed throughput, the dealership loses both capacity and customer trust.

This module identifies which jobs are delayed, why they're delayed, and what to do about each bottleneck.

## What goes in

Job cards DataFrame with columns:

| Column | Required | Description |
|--------|----------|-------------|
| `job_card_id` | Recommended | Unique job reference |
| `bay_id` | Recommended | Bay identifier |
| `accidental_job_flag` | Calculated | True/False or derivable from service_type |
| `service_type` | Optional | Contains "bodyshop", "accidental", etc. |
| `service_category` | Optional | Also used for flag derivation |
| `workshop_type` | Optional | Also used for flag derivation |

| Delay Metrics | Required | Description |
|---------------|----------|-------------|
| `parts_wait_hours` | Optional | Hours lost waiting for parts |
| `approval_wait_hours` | Optional | Hours lost waiting for insurance approval |
| `estimated_hours` | Optional | Original time estimate |
| `actual_hours` | Optional | Actual time taken |
| `rework_flag` | Optional | True if job required rework |
| `vehicles_per_bay_this_month` | Optional | Throughput metric |

## What comes out

For each flagged job:

| Field | Description |
|-------|-------------|
| `productivity_issue` | Type: parts_wait, approval_wait, severe_tat_delay, rework, low_bay_productivity, normal |
| `recommended_action` | Specific action: contact insurance, investigate parts, quality review, etc. |
| `action_priority` | Immediate, This Week, This Month, Monitor |
| `explanation` | Why this job was flagged |
| Traceability fields | source_file_name, source_sheet_name, source_row_number |

Plus a pattern-level action plan and strategic next steps.

## How the logic works — step by step

1. **Derive accidental_job_flag** using priority order:
   - Raw column exists → use it
   - service_type contains accidental keywords → True
   - service_category matches keywords → True
   - workshop_type is bodyshop/accidental → True
   - None match → False

2. **Filter for accidental jobs only** - this module focuses on bodyshop throughput.

3. **Classify issues** in priority order:
   - Severe TAT delay (>20% over estimate)
   - Parts wait (non-zero wait hours)
   - Approval wait (insurance delays)
   - Rework (quality issues)
   - Low bay productivity (<10 vehicles/bay/month)

4. **Generate per-job actions** based on issue type and available data (advisor name, bay ID, etc.).

5. **Aggregate pattern-level insights**: bay productivity ranking, bottleneck distribution, revenue impact.

## How action plans and recommendations are generated

**Record-level (per job)**: Based on issue type
- Parts wait: Investigate supply chain for that bay
- Approval wait: Escalate insurance process; assign follow-up contact
- Severe TAT delay: Review job plan with supervisor
- Rework: Quality review and technician corrective action
- Low bay productivity: Capacity utilization review

**Pattern-level (per module run)**: Systemic analysis
- Bay productivity ranking (best to worst)
- Bottleneck type distribution (parts vs approval vs rework vs idle)
- Estimated monthly revenue loss from delays

**Strategic (7/30/90 day)**: Process optimization
- 7 days: Resolve all open delays; place pre-orders
- 30 days: Pre-authorization SOP with insurers; parts ordering process
- 90 days: Set bay productivity KPI; reallocate based on data

## Where rules are used vs where AI is used

- **Rules-driven (from config/rules.yaml)**:
  - `severe_cycle_delay_pct: 0.20` - 20% TAT delay threshold
  - `low_bay_productivity: 10` - vehicles per bay threshold
  - `low_bay_active_ratio: 0.50` - active bay ratio (future use)

- **Deterministic logic**: Flag derivation, classification, action templates

- **AI usage**: None in this module - all deterministic business rules

## Assumptions

1. Job cards include time tracking data (estimates, actuals, wait hours)
2. Insurance jobs are tagged as "accidental" in some form
3. Bay ID is tracked in the system
4. Rework flags are recorded when quality issues occur

## Edge cases

- Missing accidental_job_flag: Derived from service_type/category/workshop_type
- Missing wait hours: Treated as 0 (no delay)
- Missing bay throughput: Calculated if vehicles/bay data exists
- Empty/fully normal data: Returns empty or "normal" classifications

## A worked example

**Raw input:**
```
job_card_id: RO-BS-7890
bay_id: BAY-03
service_type: "Bodyshop Repair - Insurance"
parts_wait_hours: 4.5
estimated_hours: 8
actual_hours: 12
```

**Processing:**
- service_type contains "bodyshop" → accidental_job_flag = True
- parts_wait_hours = 4.5 → Issue: parts_wait
- TAT delay = (12-8)/8 = 50% > 20% → But parts_wait takes priority (checked first)

**Output:**
```
productivity_issue: parts_wait
recommended_action: "Investigate parts supply for bay BAY-03. Job RO-BS-7890 lost 4.5 hours to parts wait. Check parts pre-ordering process for accidental jobs."
action_priority: This Week
explanation: "Parts were not available when needed, causing idle bay time."
```

---

## What to say about this in a business discussion

"This module is your bodyshop productivity audit. We look at accidental repair jobs — the insurance and collision work that should drive high margins — and figure out why they get stuck in your bays.

Every delayed job gets flagged with exactly why it's late: waiting for parts, waiting for insurance approval, or because the job took longer than estimated. We tell you which bay has the problem, how much time was lost, and what to do about it.

At the pattern level, we rank your bays from best to worst by throughput, and show you if your bottlenecks are mostly parts delays, approval delays, or rework issues.

The action plan tells you: call the insurance company for the stuck jobs this week, create a pre-order process for accident repairs by month-end, and set a 10 vehicles/bay/month target by quarter-end. No fluff — just specific steps to get your bays moving."

**Example for presentation**: "Bay BAY-03 is your worst performer at 6 vehicles/bay this month — 40% below target. They've lost 28 hours to parts delays and have 3 jobs waiting on insurance approval. We recommend pre-ordering parts for their next 5 jobs and assigning a dedicated insurance follow-up person this week."