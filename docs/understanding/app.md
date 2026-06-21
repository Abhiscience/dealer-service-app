# app.py — What It Does and Why

## Business problem this solves

Dealer managers aren't data scientists - they don't want to run code or interpret charts. They want answers: "What's wrong and what should I do about it?"

This Streamlit app provides a clean, 4-screen workflow that:
1. Lets managers upload their messy dealer files
2. Shows them what the system understood
3. Presents flagged problems with specific actions
4. Lets them download results to take to their team

## What goes in

- CSV or Excel files with dealer operational data
- Any column naming convention (system maps to standard schema)

## What comes out

- Immediate actions (red alerts)
- Pattern-level insights (top problems)
- Downloadable action plan for team meetings

## Four Screens

### Screen 1 — Home / Upload
- Platform name and description
- File upload widget
- Auto-detected module suggestion
- Module selection dropdown

### Screen 2 — Data Preview and Validation
- First 10 rows of data
- Column mapping summary (found/mapped/missing)
- Plain-English warnings about missing critical fields

### Screen 3 — Module Results (Four Panels)
- **Panel A**: KPI cards (3-5 headline numbers)
- **Panel B**: Action Required Now (red/amber alerts)
- **Panel C**: Full Analysis Output (searchable table)
- **Panel D**: Action Plan (immediate/short-term/strategic)

### Screen 4 — Download
- Full output as CSV
- Action plan as TXT
- Copy summary to clipboard

## How the logic works — step by step

1. **File upload**: CSV/Excel parsed into pandas DataFrame
2. **Module detection**: Column matching to MODULE_DETECTION signatures
3. **Data preview**: Show user what was loaded
4. **Analysis execution**: Call appropriate module's `analyze_*()` function
5. **KPI display**: Extract key metrics for cards
6. **Action extraction**: Filter for "Immediate" priority items
7. **Pattern aggregation**: Generate pattern and strategic plans
8. **Download preparation**: Format outputs for export

## Where rules are used vs where AI is used

- **Rules-driven**: All business logic (from modules)
- **Deterministic**: Module detection, column matching
- **AI usage**: None currently - pure rules engine. Future versions may add LLM-powered natural language summaries.

## Assumptions

1. Users have at least basic data literacy
2. Data files are reasonably structured (column headers)
3. Users will act on the recommendations provided

## A worked example

**User flow:**
1. Upload `parts_july.csv`
2. System detects it's Parts Stock data
3. Shows 15 under-ordered parts, 3 dead stock items
4. Displays: "Reorder now. Oil Filter is fast-moving but stock is below safe level."
5. User downloads action plan and takes it to parts manager

---

## What to say about this in a business discussion

"This isn't another dashboard collecting dust. It's an action engine. You upload whatever file you have - Excel job cards, parts inventory, customer complaints - and it tells you exactly what to do, row by row, with specific next steps.

The screen layout mirrors how you work: upload, review, action, download. Every flagged item has a recommended action. Every module run produces a ranked action plan. And nothing is hardcoded - change a threshold in rules.yaml and the whole system adapts.

This is built for the dealer manager who opens a spreadsheet and thinks 'what am I supposed to DO with this?' Now you get an answer in seconds."