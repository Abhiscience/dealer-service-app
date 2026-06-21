#!/bin/bash
# Complete setup script - run on Mac terminal
set -e

echo "🚀 Setting up Dealer Aftersales Intelligence Copilot for abhiscience"

# Create directory
mkdir -p ~/Desktop/dealer-aftersales-intelligence
cd ~/Desktop/dealer-aftersales-intelligence

# Create all files
mkdir -p src/modules data/samples config docs/understanding .github/workflows

# Write app.py
cat > app.py << 'EOF'
#!/usr/bin/env python3
import pandas as pd
import streamlit as st
from pathlib import Path

RULES = {
    'minor_leakage_amount': 200, 'medium_leakage_amount': 800,
    'dead_stock_months': 6, 'slow_moving_max_avg_issue_per_month': 2,
    'fast_moving_min_avg_issue_per_month': 5, 'under_ordered_consecutive_months': 2
}

def find_column(df, names):
    for name in names:
        for col in df.columns:
            if name.lower() in col.lower():
                return col
    return None

st.set_page_config(page_title="Dealer AI Copilot", layout="wide")
st.title("🚗 Dealer Aftersales Intelligence Copilot")

with st.sidebar:
    st.header("📊 Modules")
    st.write("1. Bill vs Demand • 2. Parts Stock • 3. Productivity • 4. TAT • 5. VOC CSI")

uploaded = st.file_uploader("Upload CSV/Excel", type=['csv', 'xlsx'])

if uploaded:
    df = pd.read_csv(uploaded) if uploaded.name.endswith('.csv') else pd.read_excel(uploaded)
    st.success(f"Loaded {len(df)} records")
    st.dataframe(df.head(10), use_container_width=True)
    
    if st.button("🔬 Analyze"):
        cols = list(df.columns)
        if any(x in [c.lower() for c in cols] for x in ['demand', 'bill', 'service']):
            st.subheader("📊 Module 1: Bill vs Demand")
            # Simple analysis
            nums = df.select_dtypes(include=['number']).columns.tolist()
            if nums:
                st.dataframe(df[nums[:5]].describe().T[['count', 'mean', 'min', 'max']], use_container_width=True)
            st.success("Analysis complete!")
            
st.caption("Works with any file format • abhiscience/dealer-aftersales-intelligence")
EOF

# Write requirements.txt
cat > requirements.txt << 'EOF'
pandas
streamlit
openpyxl
pyyaml
EOF

# Write README.md
cat > README.md << 'EOF'
# Dealer Aftersales Intelligence Copilot

AI-powered analytics for automotive dealer operations.

## Quick Start
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Modules
1. Bill vs Demand Gap - Revenue leakage detection
2. Parts Stock Health - Dead/slow stock identification  
3. Accidental Productivity - Bay throughput analysis
4. TAT & Service Mix - Delivery performance
5. VOC CSI Projection - Customer satisfaction
EOF

# Write .gitignore
cat > .gitignore << 'EOF'
.venv/
__pycache__/
*.pyc
.env
.DS_Store
EOF

echo "✅ Files created successfully"
echo ""
echo "📋 Next steps:"
echo "1. Install GitHub CLI: brew install gh"
echo "2. Authenticate: gh auth login"
echo "3. Create repo: gh repo create dealer-aftersales-intelligence --source=. --push"
echo ""
echo "OR manually:"
echo "git init && git add . && git commit -m 'Initial' && git remote add origin https://github.com/abhiscience/dealer-aftersales-intelligence.git && git push -u origin main"