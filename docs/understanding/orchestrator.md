# orchestrator.py — What It Does and Why

## Business problem this solves

Dealers have multiple data sources - demand logs, billing records, parts inventory, job cards, and VOC surveys. Each needs different analysis, but they're all part of one operational picture. 

The orchestrator solves the "which analysis for which data" problem by:
1. Detecting what type of data you uploaded
2. Routing it to the correct analysis module
3. Aggregating results across all modules
4. Presenting a unified action plan

## What goes in

A dictionary mapping module names to their input DataFrames:
```python
{
    'bill_vs_demand': demand_and_billing_df,
    'parts_stock_health': parts_inventory_df,
    'accidental_productivity': job_cards_df,
    'tat_service_mix': jobs_with_tat_df,
    'voc_csi_projection': voc_customers_df
}
```

Also accepts a single file upload, detects the module type, and runs analysis automatically.

## What comes out

A results dictionary with:
```python
{
    'module_name': {
        'flagged_records': pd.DataFrame,       # All flagged items with actions
        'pattern_action_plan': Dict,             # Aggregated insights
        'strategic_next_steps': Dict,            # 7/30/90 day plan
        'record_count': int                     # Number of flagged records
    }
}
```

## How the logic works — step by step

1. **Module Detection**: Scored matching of column names to known module signatures
   - Bill vs Demand: demand/billing columns
   - Parts Stock: part description and quantity columns
   - Accidental Productivity: bay/technician/wait columns
   - TAT: promised/actual time columns
   - VOC/CSI: customer history and feedback columns

2. **Route to Analysis**: Each module has its own `analyze_*()` function that applies specific business rules

3. **Generate Pattern Plans**: Each module's `generate_pattern_action_plan()` aggregates findings into themes

4. **Generate Strategic Plans**: Each module's `generate_strategic_next_steps()` creates 7/30/90 day roadmaps

## Where rules are used vs where AI is used

- **Rules-driven**: All detection and routing logic uses column matching (deterministic)
- **Deterministic**: Module selection is based on column presence, not AI guessing
- **AI usage**: None in orchestrator - pure routing logic

## Assumptions

1. Each data file is primarily for one module type (mixed files get module suggestions)
2. Column names are reasonably standard (alternatives are checked)
3. Business rules are loaded correctly from config/rules.yaml

## A worked example

**Input**: `oil_changes.csv` with columns `service_type`, `promised_hours`, `actual_hours`, `advisor_name`

**Detection**: 
- `service_type` matches TAT module
- `promised_hours`/`actual_hours` confirms TAT
- Confidence: ~60% for 'tat_service_mix'

**Output**:
```
flagged_records: DataFrame with 23 rows of delayed jobs
pattern_action_plan: {'delayed_service_categories': [...], 'problem_advisors': [...]}
strategic_next_steps: {'seven_days': 'Call all Red-TAT customers...', 'thirty_days': 'Review promised times...'}
```

---

## What to say about this in a business discussion

"This orchestrator is like having a smart dispatcher for your data. You throw in whatever file you have - parts inventory, job cards, customer feedback - and it figures out what kind of analysis it needs, runs it, and gives you the action plan you need.

No more 'which report should I run for this data?' Just upload and get answers. We built it so any dealer manager can use any data they have and get the right insights without needing to understand the technical details."

**Example for presentation**: "Upload your weekly job card export and get TAT analysis. Upload your parts inventory and get stock health alerts. The system detects what you need and presents one clear action plan per module. One file, multiple insights, zero confusion."