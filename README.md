# Dealer Aftersales Intelligence Copilot

AI-assisted analytics platform for automotive dealer aftersales operations.

## What It Does

This platform helps dealer managers answer critical business questions:

1. **Bill vs Demand Gap**: Which demanded repairs were never billed? Where is revenue leaking?
2. **Parts Stock Health**: Which parts are dead stock, slow-moving, or under-ordered?
3. **Complaint Detection**: Identify complaining customers from remarks (RNR, BUSY, CUT THE CALL)
4. **Accidental Job Productivity**: Is the bodyshop converting bay time into billed throughput?
5. **TAT and Service Mix Gap**: Which service types consistently miss delivery promises?
6. **VOC to CSI/NPS Projection**: Which customers are likely to give a poor score?

## Quick Start for Mac (Copy-Paste Friendly)

**No installation needed - just 5 simple steps:**

```markdown
## Quick Start on Mac

1. Open **TextEdit** → Format → Make Plain Text
2. Copy the entire code below and paste
3. Save as `dealer_ai.py` on Desktop
4. Open **Terminal** and run:
   ```
   pip3 install --user streamlit pandas
   cd ~/Desktop
   streamlit run dealer_ai.py
   ```
5. Open browser: http://localhost:8501

Your app will run locally on your Mac!
```

## Universal Column Detection

This app works with **ANY** column naming format:

| Your Column | Auto-Mapped To |
|-------------|---------------|
| `srl no` | job_card_id |
| `Job Card No` | job_card_id |
| `Customer Name` | customer_name |
| `Mobile No` | mobile_no |
| `CCE REMARK` | cce_remark |
| `WM REMARK` | wm_remark |

Just upload your file - no need to rename columns!

## Complaint Detection

The app automatically detects complaining customers from remarks:

- **RNR** (Ring No Result) - customer not answering
- **BUSY** - customer phone busy
- **CUT THE CALL** - customer disconnected

Any remark containing these keywords is flagged for follow-up.

## Project Structure

```
dealer-aftersales-intelligence/
├── app.py                      # Single-file Streamlit app (works standalone)
├── config/
│   └── rules.yaml              # All business thresholds
├── src/                        # Multi-file version (optional)
├── data/
│   └── samples/
└── docs/
    └── understanding/
```

## Run Options

### Option 1: Single File (Recommended for non-technical users)
```bash
streamlit run app.py
```

### Option 2: Multi-file version
```bash
uv venv
uv pip install pandas pyyaml streamlit
streamlit run src/app.py
```

## Business Rules

All thresholds loaded from `config/rules.yaml`:

| Module | Thresholds |
|--------|------------|
| Bill vs Demand | Minor: <$200, Medium: $200-800, Major: >$800 |
| Parts Stock | Dead stock: 6+ months, Slow-moving: ≤2/month |
| Complaints | RNR, BUSY, CUT THE CALL = complaining customers |

---

Built for dealers who want answers, not dashboards.