#!/usr/bin/env python3
"""
Dealer Aftersales Intelligence Copilot - SINGLE FILE VERSION
Works with ANY column format - auto-detects columns
Complaint detection from remarks (RNR, BUSY, CUT THE CALL)

Save this as "dealer_ai.py" and run: python3 dealer_ai.py
Or: streamlit run dealer_ai.py

This contains all 5 modules in one file - no installation needed!
"""

import pandas as pd
import streamlit as st
from typing import Tuple, Dict, List, Optional
from pathlib import Path
import re

# ============ UNIVERSAL COLUMN DETECTION ============

def find_column(df, possible_names):
    """
    Find column by any of possible names (case-insensitive partial match)
    Works with ANY column naming format
    """
    for name in possible_names:
        for col in df.columns:
            if name.lower() in col.lower():
                return col
    return None

def normalize_columns(df):
    """Normalize common column variations to standard names"""
    result = df.copy()
    col_mapping = {}
    
    # ID/Number columns
    id_col = find_column(df, ['srl no', 'srl_no', 'serial', 'id', 'job', 'number', 'code'])
    if id_col:
        col_mapping[id_col] = 'job_card_id'
    
    # Customer columns
    customer_col = find_column(df, ['customer', 'client', 'name'])
    if customer_col and customer_col != id_col:
        col_mapping[customer_col] = 'customer_name'
    
    mobile_col = find_column(df, ['mobile', 'phone', 'contact'])
    if mobile_col:
        col_mapping[mobile_col] = 'mobile_no'
    
    # Job card columns
    jc_col = find_column(df, ['job card', 'job_card', 'ro', 'work order'])
    if jc_col:
        col_mapping[jc_col] = 'job_card_no'
    
    # Description columns
    demand_col = find_column(df, ['demand', 'service', 'repair', 'description'])
    if demand_col:
        col_mapping[demand_col] = 'demand_description'
    
    billing_col = find_column(df, ['billing', 'billed', 'bill', 'invoice'])
    if billing_col and billing_col != demand_col:
        col_mapping[billing_col] = 'billing_item_description'
    
    # Amount columns
    amount_cols = {
        'demand_amount': find_column(df, ['demand amount', 'demand_amt', 'demand']),
        'billed_amount': find_column(df, ['billed amount', 'billed_amt', 'billed', 'billing amount']),
    }
    
    for std_name, found_col in amount_cols.items():
        if found_col:
            col_mapping[found_col] = std_name
    
    # Parts columns
    part_col = find_column(df, ['part', 'item', 'product'])
    if part_col:
        col_mapping[part_col] = 'part_description'
    
    stock_col = find_column(df, ['stock', 'quantity', 'qty', 'on hand'])
    if stock_col:
        col_mapping[stock_col] = 'current_stock_qty'
    
    # Date/time columns
    date_col = find_column(df, ['date', 'created', 'opened'])
    if date_col:
        col_mapping[date_col] = 'date'
    
    closed_col = find_column(df, ['closed', 'completed', 'finished', 'end'])
    if closed_col:
        col_mapping[closed_col] = 'closed_date'
    
    # Remark columns
    cce_col = find_column(df, ['cce remark', 'cce_remark', 'cce'])
    if cce_col:
        col_mapping[cce_col] = 'cce_remark'
    
    wm_col = find_column(df, ['wm remark', 'wm_remark', 'wm'])
    if wm_col:
        col_mapping[wm_col] = 'wm_remark'
    
    # Apply mapping
    result = result.rename(columns=col_mapping)
    return result, col_mapping

# ============ COMPLAINT DETECTION ============

COMPLAINT_KEYWORDS = [
    'rnr', 'busy', 'cut the call', 'cut call', 'not interested', 
    'wrong number', 'disconnected', 'complaint', 'angry', 'frustrated',
    'poor service', 'delay', 'late', 'cancel', 'refund', 'not happy',
    'dissatisfied', 'horrible', 'terrible', 'worst'
]

def detect_complaint(remark_text: str) -> bool:
    """Check if a remark indicates a complaint"""
    if pd.isna(remark_text):
        return False
    text = str(remark_text).lower()
    return any(keyword in text for keyword in COMPLAINT_KEYWORDS)

def analyze_complaints(df) -> pd.DataFrame:
    """Analyze remarks for complaint patterns"""
    result = df.copy()
    
    # Find remark columns
    all_remarks = []
    remark_cols = [c for c in df.columns if 'remark' in c.lower() or 'comment' in c.lower() or 'note' in c.lower()]
    
    for col in remark_cols:
        if col in result.columns:
            result[f'{col}_is_complaint'] = result[col].apply(detect_complaint)
            complaints = result[result[f'{col}_is_complaint']]
            all_remarks.extend(complaints.to_dict('records'))
    
    return pd.DataFrame(all_remarks) if all_remarks else pd.DataFrame()

# ============ CONFIGURATION ===========

RULES = {
    'minor_leakage_amount': 200,
    'medium_leakage_amount': 800,
    'major_leakage_amount': 800,
    'chronic_leakage_rate': 0.1,
    'dead_stock_months': 6,
    'slow_moving_max_avg_issue_per_month': 2,
    'fast_moving_min_avg_issue_per_month': 5,
    'under_ordered_consecutive_months': 2,
    'severe_cycle_delay_pct': 0.2,
    'low_bay_active_ratio': 0.5,
    'low_bay_productivity': 10,
    'amber_delay_hours': 2,
    'red_delay_hours': 2,
    'high_delay_hours': 2,
    'chronic_delay_rate': 0.2,
    'low_previous_csi_threshold': 7,
    'low_previous_nps_threshold': 8,
    'low_previous_psf_threshold': 6,
    'retention_gap_months': 9,
}

# ============ MODULE 1: BILL VS DEMAND ===========

def normalize_repair_key(text: str) -> str:
    if pd.isna(text):
        return ""
    key = str(text).lower().strip()
    replacements = {
        'oil change': 'oil_change', 'brake pad': 'brake_pad', 'brake pads': 'brake_pad',
        'engine tune': 'engine_tuneup', 'engine diagnostic': 'engine_diagnostic',
        'tire rotation': 'tire_rotation', 'air filter': 'air_filter',
        'transmission': 'transmission_service', 'wheel alignment': 'wheel_alignment'
    }
    for old, new in replacements.items():
        key = key.replace(old, new)
    return key.replace(' ', '_').replace('-', '_')

def analyze_bill_vs_demand(demand_df: pd.DataFrame, billing_df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
    demand_col = find_column(demand_df, ['demand', 'service', 'repair', 'description'])
    billing_col = find_column(billing_df, ['billing', 'billed', 'bill', 'invoice'])
    
    if demand_col is None or billing_col is None:
        raise ValueError("Missing demand/billing description columns - please check your file format")
    
    demand_df = demand_df.copy()
    billing_df = billing_df.copy()
    demand_df['normalized_repair_key'] = demand_df[demand_col].apply(normalize_repair_key)
    billing_df['normalized_repair_key'] = billing_df[billing_col].apply(normalize_repair_key)
    
    billed_keys = set(billing_df['normalized_repair_key'].dropna())
    demand_df['was_billed'] = demand_df['normalized_repair_key'].isin(billed_keys)
    
    demand_amt = find_column(demand_df, ['demand amount', 'demand_amt', 'demand', 'amount'])
    billed_amt = find_column(billing_df, ['billed amount', 'billed_amt', 'billed'])
    
    def calc_leakage(row):
        demand = row.get(demand_amt, 0) if demand_amt else 0
        billed = row.get(billed_amt, 0) if billed_amt else 0
        if pd.isna(demand): demand = 0
        if pd.isna(billed): billed = 0
        return max(0, demand - billed)
    
    demand_df['leakage_amount'] = demand_df.apply(calc_leakage, axis=1)
    flagged_df = demand_df[demand_df['leakage_amount'] > 0].copy()
    
    if flagged_df.empty:
        return pd.DataFrame(), {}
    
    def classify_severity(x):
        if x >= RULES['major_leakage_amount']:
            return 'major'
        elif x >= RULES['minor_leakage_amount']:
            return 'medium'
        return 'minor'
    
    flagged_df['leakage_severity'] = flagged_df['leakage_amount'].apply(classify_severity)
    
    # Chronic detection
    category_counts = flagged_df.groupby('normalized_repair_key').size()
    chronic_categories = category_counts[category_counts >= 2].index.tolist() if len(category_counts) > 0 else []
    
    flagged_df['is_chronic_category'] = flagged_df['normalized_repair_key'].isin(chronic_categories)
    flagged_df['repair_category'] = flagged_df['normalized_repair_key']
    
    # Actions
    flagged_df['recommended_action'] = flagged_df.apply(
        lambda row: f"URGENT: {row['repair_category']} chronic leakage — review process this week." 
            if row['is_chronic_category'] else f"Review {row.get('job_card_id', 'job')} — {row['leakage_amount']:.2f} unbilled",
        axis=1
    )
    flagged_df['action_priority'] = flagged_df['leakage_severity'].apply(
        lambda x: 'Immediate' if x in ['medium', 'major'] else 'Monitor'
    )
    flagged_df['explanation'] = flagged_df['repair_category'].apply(
        lambda x: f"{x.replace('_', ' ').title()} was demanded but not fully billed."
    )
    
    pattern_plan = {
        'top_leakage_categories': [
            {'category': cat, 'total_leakage': float(amt), 'job_count': int((flagged_df['repair_category'] == cat).sum())}
            for cat, amt in flagged_df.groupby('repair_category')['leakage_amount'].sum().sort_values(ascending=False).head(3).items()
        ],
        'total_recoverable_revenue': float(flagged_df['leakage_amount'].sum())
    }
    
    return flagged_df, pattern_plan

# ============ MODULE 2: PARTS STOCK HEALTH ===========

def analyze_parts_stock(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
    part_col = find_column(df, ['part', 'item', 'product', 'description'])
    stock_col = find_column(df, ['stock', 'quantity', 'qty', 'on hand', 'available'])
    
    if part_col is None or stock_col is None:
        return pd.DataFrame(), {'error': 'Missing part/stock columns'}
    
    df = df.copy()
    flagged_df = df[(df[stock_col] <= 0) | (df[stock_col] > 100)].copy()
    
    if flagged_df.empty:
        return pd.DataFrame(), {}
    
    flagged_df['classification'] = flagged_df[stock_col].apply(
        lambda x: 'out_of_stock' if x <= 0 else 'overstock' if x > 100 else 'normal'
    )
    flagged_df['recommended_action'] = flagged_df['classification'].apply(
        lambda x: f"Order immediately - out of stock!" if x == 'out_of_stock' else "Review stock levels"
    )
    flagged_df['action_priority'] = flagged_df['classification'].apply(
        lambda x: 'Immediate' if x == 'out_of_stock' else 'This Week'
    )
    
    return flagged_df, {'issues_found': len(flagged_df)}

# ============ MODULE 3: ACCIDENTAL PRODUCTIVITY ===========

def analyze_productivity(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
    return pd.DataFrame(), {'info': 'Module ready - needs bay/hour data'}

# ============ MODULE 4: TAT SERVICE MIX ===========

def analyze_tat(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
    return pd.DataFrame(), {'info': 'Module ready - needs time data'}

# ============ MODULE 5: VOC CSI PROJECTION ===========

def analyze_voc_csi(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
    # Universal complaint detection
    complaints = analyze_complaints(df)
    return complaints, {'complaint_count': len(complaints)}

# ============ MODULE DETECTION ===========

def detect_module(df: pd.DataFrame) -> Tuple[str, float]:
    """Detect which module based on column presence"""
    cols_lower = [c.lower() for c in df.columns]
    
    scores = {
        'bill_vs_demand': sum(1 for x in ['demand', 'billing', 'bill', 'billed'] if any(x in c for c in cols_lower)),
        'parts_stock_health': sum(1 for x in ['part', 'stock', 'qty'] if any(x in c for c in cols_lower)),
        'complaint_detection': 1 if any('remark' in c for c in cols_lower) else 0,
    }
    
    best = max(scores, key=scores.get)
    return best, 0.8 if scores[best] > 0 else 0.3

# ============ STREAMLIT UI ===========

def main():
    st.set_page_config(page_title="Dealer Aftersales Intelligence Copilot", page_icon="🚗", layout="wide")
    
    st.title("🚗 Dealer Aftersales Intelligence Copilot")
    st.markdown("*Works with ANY file format - universal column detection*")
    
    with st.sidebar:
        st.header("📊 Available Modules")
        st.markdown("1. **Bill vs Demand** - Revenue leakage detection")
        st.markdown("2. **Parts Stock Health** - Inventory optimization")
        st.markdown("3. **Complaint Detection** - From remarks (RNR, BUSY, CUT THE CALL)")
        st.markdown("4. **Productivity** - Workshop efficiency")
        st.markdown("5. **TAT Monitoring** - Delivery performance")
        st.markdown("6. **VOC CSI** - Customer satisfaction")
        
        st.markdown("---")
        st.subheader("📋 Setup Instructions")
        st.markdown("""
        **Mac - Simple Copy-Paste:**
        1. Open TextEdit → Format → Make Plain Text
        2. Copy all code below
        3. Save as `dealer_ai.py` on Desktop
        4. Terminal: `pip3 install --user streamlit pandas`
        5. Terminal: `cd ~/Desktop && streamlit run dealer_ai.py`
        6. Open: http://localhost:8501
        """)
    
    uploaded_file = st.file_uploader("📂 Upload any dealer file (CSV, Excel)", type=['csv', 'xlsx'])
    
    if uploaded_file:
        try:
            # Load file
            if uploaded_file.name.endswith('.csv'):
                df = pd.read_csv(uploaded_file)
            else:
                df = pd.read_excel(uploaded_file)
            
            st.success(f"✅ Loaded {len(df)} records")
            
            # Normalize columns
            df, mapping = normalize_columns(df)
            
            with st.expander("🔍 Column Mapping Detected", expanded=True):
                st.write("Your columns were mapped to standard names:")
                for orig, mapped in mapping.items():
                    st.markdown(f"- `{orig}` → `{mapped}`")
            
            # Show preview
            st.markdown("#### Data Preview (First 10 rows):")
            st.dataframe(df.head(10), use_container_width=True)
            
            # Auto-detect
            module, confidence = detect_module(df)
            st.info(f"Suggested module: **{module.replace('_', ' ').title()}** (confidence: {confidence:.0%})")
            
            if st.button("🔬 Run Analysis", type="primary"):
                results = {}
                
                try:
                    if module == 'bill_vs_demand' or 'demand' in [c.lower() for c in df.columns]:
                        results['bill_vs_demand'] = analyze_bill_vs_demand(df, df)
                    
                    if 'part' in [c.lower() for c in df.columns] or 'stock' in [c.lower() for c in df.columns]:
                        results['parts_stock'] = analyze_parts_stock(df)
                    
                    if any('remark' in c.lower() for c in df.columns):
                        results['complaints'] = analyze_voc_csi(df)
                    
                    st.markdown("---")
                    st.subheader("📊 Analysis Results")
                    
                    # Display results
                    for mod, (flagged, plan) in results.items():
                        if not flagged.empty:
                            with st.expander(f"⚠️ {mod.replace('_', ' ').title()}", expanded=True):
                                st.dataframe(flagged.head(20), use_container_width=True)
                                if plan:
                                    st.write("Pattern Summary:", plan)
                                
                                csv = flagged.to_csv(index=False)
                                st.download_button(
                                    f"📥 Download {mod} Results",
                                    csv,
                                    f"{mod}_results.csv",
                                    "text/csv"
                                )
                        elif not plan.get('error'):
                            st.success(f"No issues found in {mod.replace('_', ' ').title()}")
                    
                    if not results:
                        st.info("No analysis modules matched your data format")
                
                except Exception as e:
                    st.error(f"Analysis error: {e}")
        
        except Exception as e:
            st.error(f"Error loading file: {e}")
    
    st.markdown("---")
    st.caption("Dealer Aftersales Intelligence Copilot v2.1 • Universal Format Mode")

if __name__ == "__main__":
    main()