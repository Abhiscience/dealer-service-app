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

1. Open **Terminal** (Applications → Utilities → Terminal)
2. Run these commands:
   ```bash
   cd /opt/data/dealer-aftersales-intelligence
   source .venv/bin/activate
   streamlit run app.py
   ```
3. Open browser: http://localhost:8501

Your app will run locally on your Mac!
```

## 🚀 Enhanced Features (All 6 Complete)

### Feature 1: Universal File Reading & Auto Intelligence
- Accepts ANY column naming format - auto-maps columns via NLP
- Detects column types from content (dates, ratings, amounts, text)
- Auto-predicts which module to run - no manual selection needed
- Works with: CSV, Excel, PDF, Word, JPG, PNG, WEBP

### Feature 2: Photo & Image Upload & Interpretation
- Upload vehicle photos, job cards, handwritten forms
- OCR extracts text when tesseract is installed
- Identifies job cards, amounts, dates, complaints in images

### Feature 3: AI Chatbot on Data
- Ask questions in plain English: "Which customers are complaining?"
- Questions the bot understands:
  - "Which customers are complaining?"
  - "What is my parts leakage this month?"
  - "Which parts are out of stock?"
  - "What should I focus on this week?"
- Bot suggests proactive questions after upload

### Feature 4: Enhanced Visualizations & Reports
- Bar charts, line charts, pie charts for all modules
- Visual dashboards with color-coded alerts
- Professional PDF report download
- Action plans with priorities and timelines

### Feature 5: Email Integration
- Enter email to receive PDF report
- Email button appears after analysis
- Professional format for dealer principals/managers

### Feature 6: Multiple File Upload
- Upload multiple files at once
- Mix of CSV, Excel, PDF, images supported
- Combined unified analysis across all files
- Shows which insights came from which file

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
| Any variation | Automatically detected! |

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
├── app.py                      # Enhanced Streamlit app (all features)
├── config/
│   └── rules.yaml              # All business thresholds
├── data/
│   └── samples/
│       └── sample_complaints.csv
└── docs/
    └── understanding/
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