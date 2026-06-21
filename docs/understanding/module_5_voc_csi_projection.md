# module_5_voc_csi_projection.py — What It Does and Why

## Business problem this solves

CSI scores and NPS surveys come in AFTER the customer has already decided they're unhappy. By then, damage is done - the customer has complained, maybe escalated on social media, maybe taken their car elsewhere.

This module is predictive: we look at Voice of Customer (VOC) signals and customer history during or immediately after their visit, and predict which customers are LIKELY to give low scores. This lets you reach out BEFORE they submit that survey, fix the problem, and potentially turn a detractor into a promoter.

## What goes in

VOC/customer DataFrame with:

| Column | Required | Description |
|--------|----------|-------------|
| `customer_id` | Recommended | Customer identifier |
| `job_card_id` | Recommended | Recent job reference |
| `voc_negative_flag` | Optional | True if negative feedback received |
| `voc_positive_flag` | Optional | True if positive feedback received |
| `has_complaint` | Alternative | Alternative to voc_negative_flag |
| `has_praise` | Alternative | Alternative to voc_positive_flag |

| History Columns | Required | Description |
|-----------------|----------|-------------|
| `previous_csi_score` | Optional | Last CSI score (out of 10) |
| `previous_nps_score` | Optional | Last NPS score |
| `previous_psf_score` | Optional | Previous PSF score |
| `last_csi_score` | Alternative | Alternative to previous_csi_score |
| `gap_months_since_last_visit` | Optional | Months since last visit |
| `months_since_last_visit` | Alternative | Alternative column name |

| Behavior Columns | Optional | Description |
|------------------|----------|-------------|
| `upsell_declined` | Optional | True if customer declined additional work |
| `declined_additional_work` | Alternative | Alternative column |
| `is_repeat_visit` | Optional | True if customer visited recently |
| `repeat_visit_flag` | Alternative | Alternative column |
| `psf_complaint` | Optional | PSF-specific complaint |
| `has_psf_complaint` | Alternative | Alternative column |

## What comes out

For each flagged customer:

| Field | Description |
|-------|-------------|
| `csi_risk_level` | high, medium, or low |
| `risk_score` | Numeric risk score (0-1) |
| `recommended_action` | Specific action: who to call, what to say |
| `action_priority` | Immediate, This Week, This Month, Monitor |
| `explanation` | Why this risk level |
| Traceability | source_file_name, source_sheet_name, source_row_number |

Plus a pattern-level action plan and strategic next steps.

## How the logic works — step by step

1. **Assess customer history**:
   - Low previous CSI score (<=7) → Risk factor
   - Long absence (9+ months) → Retention risk
   - Previous NPS/PSF scores → Additional risk signal

2. **Assess VOC signals**:
   - Negative feedback only → Strong risk
   - Mixed signals (both positive and negative) → Moderate risk
   - Upsell declined + complaint → Trust issue risk

3. **Calculate risk level** based on combined factors:
   - **High risk**: Low CSI history + repeat complaint, OR trust issue (upsell declined + complaint), OR retention risk with negative history
   - **Medium risk**: Either negative VOC or retention risk alone
   - **Low risk**: No concerning factors

4. **Generate per-customer actions**:
   - High risk: Immediate call, often by service manager not advisor
   - Medium risk: Follow-up call within 48 hours
   - Retention risk: Special offer to bring them back

5. **Aggregate pattern insights**: Risk counts, dissatisfaction drivers, problem advisors, revenue at risk.

## How action plans and recommendations are generated

**Record-level (per customer)**: Based on risk level and signals
- High CSI + repeat visit + complaint: IMMEDIATE call by service manager; offer complimentary check
- High CSI + strong negative feedback: Call within 24h; escalate to supervisor
- Medium CSI + mixed signals: Follow-up within 48h by advisor
- Low CSI + upsell declined + complaint: Service manager review; don't push further
- Retention risk: Send special offer to win them back

**Pattern-level (per module run)**: Portfolio view
- Count of High/Medium/Low CSI risk customers
- Top dissatisfaction drivers (delay, advisor behavior, repeat repair, etc.)
- Advisors whose customers appear in High risk list most frequently
- Retention-risk customer count and estimated revenue at risk

**Strategic (7/30/90 day)**: Customer experience transformation
- 7 days: Call all high-risk customers; log outcomes
- 30 days: Debrief advisors on top themes; fix process issues
- 90 days: Build feedback-to-action loop; set CSI intervention targets

## Where rules are used vs where AI is used

- **Rules-driven (from config/rules.yaml)**:
  - `low_previous_csi_threshold: 7` - CSI score threshold for concern
  - `low_previous_nps_threshold: 8` - NPS threshold for concern
  - `low_previous_psf_threshold: 6` - PSF threshold for concern
  - `high_delay_hours: 2` - TAT delay concern threshold
  - `retention_gap_months: 9` - Months before retention risk

- **Deterministic logic**: Risk factor counting, classification rules

- **AI usage**: None in this module - rules-based risk assessment. Future versions may use NLP for detailed VOC text analysis.

## Assumptions

1. VOC signals are captured at or near visit time (not just survey responses)
2. Previous CSI/NPS scores are available (last 1-3 visits)
3. Customer identity is consistent across visits
4. "Upsell declined" indicates possible trust or price sensitivity

## Edge cases

- Missing previous scores: Treated as 10 (neutral)
- Missing gap months: Treated as 0 (recent visit)
- Missing VOC columns: Risk factors not counted for those
- All customers low risk: No flagged records returned

## A worked example

**Raw input:**
```
customer_id: CUST-12345
job_card_id: RO-98765
previous_csi_score: 6
gap_months_since_last_visit: 11
has_complaint: true
upsell_declined: true
```

**Processing:**
- CSI 6 <= 7 (low_previous_csi_threshold) → risk_factor: low_history
- Gap 11 >= 9 (retention_gap_months) → risk_factor: retention_risk
- Has complaint + upsell declined → risk_factor: trust_issue
- Risk level: high

**Output:**
```
csi_risk_level: high
risk_score: 0.85
recommended_action: "IMMEDIATE ACTION: Call customer CUST-12345 today. Prior CSI 6/10, repeat complaint, not returned in 11 months. Assign to service manager — not advisor. Offer complimentary service check-in."
action_priority: Immediate
explanation: "Customer with low previous CSI score has not returned in 9+ months — highest retention risk."
```

---

## What to say about this in a business discussion

"This is your early warning system for customer satisfaction. Instead of waiting for that CSI survey to tell you a customer is unhappy, we predict it while they're still in the building.

We look at four things: their history (did they give low scores before?), their behavior (did they complain today? Decline upsell work?), their timing (haven't seen them in 9 months?), and whether they're a repeat visitor with complaints (double trouble).

Every high-risk customer gets an immediate action: 'Call Sarah Johnson today - she gave you a 6/10 last time, complained today, and hasn't been back in 11 months. The service manager, not her advisor, should call and offer a complimentary check.'

The pattern view tells you which advisors are generating the most unhappy customers and what the top complaint themes are - so you can coach your team and fix process issues, not just react to individual complaints."

**Example for presentation**: "You have 23 high CSI risk customers this period - 7 haven't returned in 9+ months and will need retention offers, 10 had strong negative feedback. Top advisors by risk: Mike Chen (5 high-risk), Priya Patel (4). We recommend calling all high-risk customers this week and addressing the top complaint themes: long wait times and upsell pressure."