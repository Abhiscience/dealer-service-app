# Dealer Aftersales Intelligence Copilot

Rules-based analytics for automotive dealer aftersales, built with AI assistance by [Abhinav Sharma](https://github.com/Abhiscience), who spent 13+ years in dealer service operations at Maruti Suzuki and Hyundai.

The sample data is illustrative. The design documents are in [dealer-aftersales-intelligence-copilot](https://github.com/Abhiscience/dealer-aftersales-intelligence-copilot).

![Results screen on the sample file: leakage value, leakage rate and urgent actions](docs/images/results.png)

*Results for the included sample file.*

## What It Does

This platform helps dealer managers answer five critical business questions:

1. **Bill vs Demand Gap**: Which demanded repairs were never billed? Where is revenue leaking?
2. **Parts Stock Health**: Which parts are dead stock, slow-moving, or under-ordered?
3. **Accidental Job Productivity**: Is the bodyshop converting bay time into billed throughput?
4. **TAT and Service Mix Gap**: Which service types consistently miss delivery promises?
5. **VOC to CSI/NPS Projection**: Which customers are likely to give a poor score before they submit it?

## Project Structure

```
dealer-aftersales-intelligence/
├── config/
│   └── rules.yaml              # All business thresholds (never hardcoded)
├── src/
│   ├── orchestrator.py         # Module detection and routing
│   └── modules/
│       ├── module_1_bill_vs_demand.py
│       ├── module_2_parts_stock_health.py
│       ├── module_3_accidental_productivity.py
│       ├── module_4_tat_service_mix.py
│       └── module_5_voc_csi_projection.py
├── app.py                      # Streamlit UI
├── data/
│   └── samples/                # Sample data files
├── docs/
│   └── understanding/          # Plain-English explanations for every file
└── tests/
    ├── test_modules.py         # Checks each module's results
    └── test_app.py             # Checks that every results screen loads
```

## Quick Start

```bash
# Install dependencies
uv venv
uv pip install pandas pyyaml streamlit openpyxl pytest

# Run the app
uv run streamlit run app.py

# Run tests
uv run pytest tests
```

## Business Rules (config/rules.yaml)

All thresholds are loaded from `config/rules.yaml` - never hardcoded in the modules:

| Module | Thresholds |
|--------|------------|
| Bill vs Demand | Minor: <$200, Medium: $200-800, Major: >$800, Chronic: >10% rate |
| Parts Stock | Dead stock: 6+ months, Slow-moving: ≤2/month, Fast-moving: ≥5/month |
| Accidental | Severe delay: >20% over estimate, Low productivity: <10 vehicles/bay |
| TAT | Amber/Red: ≥2h delay, Chronic: >20% delay rate |
| VOC/CSI | Low CSI: ≤7, Low NPS: ≤8, Retention gap: ≥9 months |

## Action Levels

Every output includes three levels of recommendations:

1. **Record-level**: Specific action for each flagged item (e.g., "Call customer CUST-123 within 24 hours...")
2. **Pattern-level**: Thematic action plan (top 3 issues by impact)
3. **Strategic**: 7/30/90 day roadmap for leadership

## Documentation

Every module has a matching plain-English explanation in `docs/understanding/`:
- What problem it solves
- What data to provide
- How the logic works step-by-step
- Worked examples

## Non-Negotiable Constraints

1. ✅ Every file has a plain-English explanation document
2. ✅ Every output carries a specific `recommended_action` and `action_priority`
3. ✅ All thresholds come from config/rules.yaml

---

Built for dealers who want answers, not dashboards.