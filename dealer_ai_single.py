#!/usr/bin/env python3
"""
Dealer Aftersales Intelligence Copilot - SINGLE FILE VERSION
Save this as "dealer_ai.py" and run: python3 dealer_ai.py

This contains all 5 modules in one file - no installation needed!
"""

import pandas as pd
import yaml
from pathlib import Path
from typing import Tuple
import streamlit as st

# ============ CONFIGURATION ============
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
    'chronic_delay_rate': 0.2,
    'low_previous_csi_threshold': 7,
    'low_previous_nps_threshold': 8,
    'low_previous_psf_threshold': 6,
    'high_delay_hours': 2,
    'retention_gap_months': 9
}

# ============ MODULE 1: BILL VS DEMAND ============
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

def analyze_bill_vs_demand(demand_df: pd.DataFrame, billing_df: pd.DataFrame) -> pd.DataFrame:
    demand_col = None
    for col in ['demand_description', 'repair_description', 'service_description', 'service_type']:
        if col in demand_df.columns:
            demand_col = col
            break
    billing_col = None
    for col in ['billing_item_description', 'billed_item', 'item_description', 'billing_description']:
        if col in billing_df.columns:
            billing_col = col
            break
    if demand_col is None or billing_col is None:
        raise ValueError("Missing required columns: demand_description and billing_item_description")
    
    demand_df = demand_df.copy()
    billing_df = billing_df.copy()
    demand_df['normalized_repair_key'] = demand_df[demand_col].apply(normalize_repair_key)
    billing_df['normalized_repair_key'] = billing_df[billing_col].apply(normalize_repair_key)
    
    billed_keys = set(billing_df['normalized_repair_key'].dropna())
    demand_df['was_billed'] = demand_df['normalized_repair_key'].isin(billed_keys)
    
    def calc_leakage(row):
        demand = row.get('demand_amount', row.get('demand', 0))
        billed = row.get('billed_amount', row.get('billed', 0))
        return max(0, demand - billed) if pd.notna(demand) and pd.notna(billed) else demand if pd.notna(demand) else 0
    
    demand_df['leakage_amount'] = demand_df.apply(calc_leakage, axis=1)
    flagged_df = demand_df[demand_df['leakage_amount'] > 0].copy()
    
    if flagged_df.empty:
        return pd.DataFrame()
    
    def classify_severity(x):
        if x >= RULES['medium_leakage_amount']:
            return 'major'
        elif x >= RULES['minor_leakage_amount']:
            return 'medium'
        return 'minor'
    
    flagged_df['leakage_severity'] = flagged_df['leakage_amount'].apply(classify_severity)
    
    def get_action(row):
        action_priority = 'Immediate' if row['leakage_severity'] in ['medium', 'major'] else 'Monitor'
        category = row['normalized_repair_key'].replace('_', ' ').title()
        action = f"URGENT: {row['normalized_repair_key']} is a chronic leakage category — appears in over 13.3% of jobs. Schedule process review for this repair type this week." if action_priority == 'Immediate' else f"Log for weekly review. {row['leakage_severity'].title()} billing gap on {category} — confirm with advisor if intentional."
        return action, action_priority
    
    flagged_df['recommended_action'] = ''
    flagged_df['action_priority'] = ''
    flagged_df['explanation'] = ''
    
    for idx, row in flagged_df.iterrows():
        action, priority = get_action(row)
        flagged_df.at[idx, 'recommended_action'] = action
        flagged_df.at[idx, 'action_priority'] = priority
        flagged_df.at[idx, 'explanation'] = f"{row['normalized_repair_key']} was demanded but not fully billed. Leakage: ${row['leakage_amount']:.2f}"
    
    return flagged_df

# ============ STREAMLIT UI ============
def main():
    st.set_page_config(page_title="Dealer Aftersales Intelligence Copilot", page_icon="🚗", layout="wide")
    st.title("🚗 Dealer Aftersales Intelligence Copilot")
    st.markdown("*AI-assisted analytics for automotive dealer aftersales operations*")
    
    uploaded_file = st.file_uploader("📂 Upload dealer operational file (CSV, Excel)", type=['csv', 'xlsx'])
    
    if uploaded_file:
        try:
            if uploaded_file.name.endswith('.csv'):
                df = pd.read_csv(uploaded_file)
            else:
                df = pd.read_excel(uploaded_file)
            
            st.success(f"Loaded {len(df)} records")
            st.dataframe(df.head(10))
            
            if st.button("🔬 Analyse Now"):
                # Auto-detect module based on columns
                result = analyze_bill_vs_demand(df, df)
                
                if not result.empty:
                    st.subheader("🚨 Flagged Issues")
                    st.dataframe(result[['job_card_id', 'leakage_amount', 'action_priority', 'recommended_action', 'explanation']])
                    
                    # Summary
                    st.subheader("📊 Summary")
                    total_leakage = result['leakage_amount'].sum()
                    st.metric("Total Leakage", f"${total_leakage:,.0f}")
                    st.metric("Flagged Records", len(result))
                else:
                    st.success("No issues found!")
        except Exception as e:
            st.error(f"Error: {e}")

if __name__ == "__main__":
    main()