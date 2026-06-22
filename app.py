#!/usr/bin/env python3
"""
Dealer Aftersales Intelligence Copilot - CLEAN VERSION
Professional UI | Universal Column Detection | Complaint Detection
"""
import pandas as pd
import streamlit as st
from typing import Tuple, Dict, List
import re
import io

# ============ AUTO DETECTION ============

def auto_detect_delimiter(file) -> str:
    """Auto-detect CSV delimiter (comma, tab, semicolon)"""
    file.seek(0)
    sample = file.read(2000).decode('utf-8', errors='ignore')
    file.seek(0)
    if '\t' in sample and sample.count('\t') > sample.count(','):
        return '\t'
    elif ';' in sample:
        return ';'
    return ','

def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize ANY column names to standard format"""
    result = df.copy()
    col_map = {}
    
    # Track which targets are already mapped to avoid duplicates
    used_targets = set()
    
    for col in df.columns:
        col_lower = str(col).lower().strip()
        
        # Job Card / Serial No detection - only map ONE
        if any(x in col_lower for x in ['srl no', 'serial no', 'job card', 'ro no', 'jobcard', 'customer id']):
            if 'job_card_id' not in used_targets:
                col_map[col] = 'job_card_id'
                used_targets.add('job_card_id')
        # Customer name
        elif any(x in col_lower for x in ['customer', 'client']) and 'name' in col_lower:
            if 'customer_name' not in used_targets:
                col_map[col] = 'customer_name'
                used_targets.add('customer_name')
        # Mobile
        elif any(x in col_lower for x in ['mobile', 'phone']):
            if 'mobile_no' not in used_targets:
                col_map[col] = 'mobile_no'
                used_targets.add('mobile_no')
            elif 'mobile_no_2' not in used_targets:
                col_map[col] = 'mobile_no_2'
                used_targets.add('mobile_no_2')
        # Remark columns (handle extra spaces like "CCE  REMARK")
        elif 'remark' in col_lower:
            if 'cce' in col_lower and 'cce_remark' not in used_targets:
                col_map[col] = 'cce_remark'
                used_targets.add('cce_remark')
            elif 'wm' in col_lower and 'wm_remark' not in used_targets:
                col_map[col] = 'wm_remark'
                used_targets.add('wm_remark')
            elif 'remark' not in used_targets:
                col_map[col] = 'remark'
                used_targets.add('remark')
        # Date
        elif 'date' in col_lower and 'date' not in used_targets:
            col_map[col] = 'date'
            used_targets.add('date')
        # Amount/Demand
        elif any(x in col_lower for x in ['demand', 'amount', 'bill']) and 'demand_amount' not in used_targets:
            col_map[col] = 'demand_amount'
            used_targets.add('demand_amount')
        # Parts
        elif any(x in col_lower for x in ['part', 'stock', 'qty']) and 'part_description' not in used_targets:
            col_map[col] = 'part_description'
            used_targets.add('part_description')
        # Technician
        elif any(x in col_lower for x in ['tech', 'advisor', 'mechanic']) and 'technician' not in used_targets:
            col_map[col] = 'technician'
            used_targets.add('technician')
    
    return result.rename(columns=col_map)

def detect_complaint(text) -> bool:
    """Detect complaint keywords in text"""
    if pd.isna(text):
        return False
    keywords = ['rnr', 'busy', 'cut the call', 'cut call', 'not interested', 
                'wrong number', 'disconnected', 'angry', 'frustrated', 'dissatisfied',
                'poor', 'terrible', 'horrible', 'not solved', 'rated poor']
    text_lower = str(text).lower()
    return any(k in text_lower for k in keywords)

def analyze_complaints(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
    """Analyze complaints from remark columns - deduplicate by job card"""
    remark_cols = [c for c in df.columns if 'remark' in c.lower()]
    all_complaints = []
    seen_jobs = set()
    
    for col in remark_cols:
        for _, row in df.iterrows():
            text = row.get(col, '')
            if detect_complaint(text):
                job_id = row.get('job_card_id') or row.get('Job Card No') or row.get('srl no')
                job_id = str(job_id) if job_id is not None and not pd.isna(job_id) else ''
                
                if job_id and job_id not in seen_jobs:
                    seen_jobs.add(job_id)
                    all_complaints.append({
                        'job_card_id': job_id,
                        'customer_name': row.get('customer_name', row.get('Customer Name', 'Unknown')),
                        'remark_type': col,
                        'complaint_text': str(text)[:100],
                        'detected': 'Complaint'
                    })
    
    complaint_df = pd.DataFrame(all_complaints)
    plan = {'complaint_count': len(complaint_df)}
    return complaint_df, plan

def calculate_health_score(df: pd.DataFrame, results: Dict) -> int:
    """Calculate health score 0-100"""
    score = 100
    
    if 'complaints' in results and len(results['complaints'][0]) > 0:
        count = len(results['complaints'][0])
        score -= min(50, count * 15)  # Each complaint deducts 15 points, max 50
    
    return max(0, min(100, int(score)))

def generate_action_plan(df: pd.DataFrame, results: Dict) -> str:
    """Generate business action plan"""
    actions = []
    
    if 'complaints' in results and len(results['complaints'][0]) > 0:
        count = len(results['complaints'][0])
        customers = results['complaints'][0].get('customer_name', ['customers'])
        actions.append(f"""### 🔴 CUSTOMER COMPLAINTS - ACT TODAY
- **{count} customers** flagged: {', '.join(customers[:3]) if len(customers) > 0 else 'See list below'}
- **Action:** Call immediately (RNR/BUSY/CUT THE CALL issues)
- **Who:** Service Advisor
- **Why:** Complaints = Poor CSI = Dealer Ratings Impact
""")
    
    if not actions:
        actions.append("### ✅ ALL CLEAR - No major issues detected")
    
    return "\n\n".join(actions)

# ============ STREAMLIT APP ============

def main():
    st.set_page_config(page_title="Dealer Aftersales Intelligence", page_icon="🚗", layout="wide")
    
    # Header
    st.markdown("""
    <style>
    .health-excellent { background: linear-gradient(90deg, #10b981, #059669); padding: 20px; border-radius: 10px; color: white; text-align: center; }
    .health-good { background: linear-gradient(90deg, #f59e0b, #d97706); padding: 20px; border-radius: 10px; color: white; text-align: center; }
    .health-poor { background: linear-gradient(90deg, #ef4444, #dc2626); padding: 20px; border-radius: 10px; color: white; text-align: center; }
    </style>
    """, unsafe_allow_html=True)
    
    st.title("🚗 Dealer Aftersales Intelligence Copilot")
    st.markdown("### Upload files • Get instant insights • Action plans with WHO/WHAT/WHY")
    
    # File Upload
    uploaded = st.file_uploader("📂 Upload CSV, Excel, PDF, or Images", 
                              type=['csv', 'xlsx', 'xls', 'pdf', 'jpg', 'jpeg', 'png'],
                              accept_multiple_files=True)
    
    if uploaded:
        dfs = []
        for f in uploaded:
            try:
                if f.name.endswith('.csv') or f.name.endswith('.txt'):
                    delim = auto_detect_delimiter(f)
                    f.seek(0)
                    dfs.append(pd.read_csv(f, sep=delim))
                elif f.name.endswith(('.xlsx', '.xls')):
                    dfs.append(pd.read_excel(f))
            except Exception as e:
                st.error(f"Error reading {f.name}: {e}")
        
        if dfs:
            df = pd.concat(dfs, ignore_index=True)
            st.success(f"✅ Loaded {len(df)} records from {len(dfs)} file(s)")
            
            # Show data preview
            with st.expander("📋 Data Preview & Column Detection", expanded=True):
                st.write("**First 10 rows:**")
                st.dataframe(df.head(10), use_container_width=True)
                
                # Normalize & Analyze
                original_cols = list(df.columns)
                df = normalize_columns(df)
                results = {'complaints': analyze_complaints(df)}
                
                # Show what was detected
                st.write("**Columns Detected:**")
                st.write(f"- `job_card_id`: {'✅ Found' if 'job_card_id' in df.columns else '❌ Missing'}")
                st.write(f"- `customer_name`: {'✅ Found' if 'customer_name' in df.columns else '❌ Missing'}")
                st.write(f"- `cce_remark`: {'✅ Found' if 'cce_remark' in df.columns else '❌ Missing'}")
                st.write(f"- `wm_remark`: {'✅ Found' if 'wm_remark' in df.columns else '❌ Missing'}")
            
            # Tabs
            tab1, tab2, tab3 = st.tabs(["📊 Dashboard", "📁 Data", "💬 Chat"])
            
            with tab1:
                col1, col2 = st.columns(2)
                
                with col1:
                    score = calculate_health_score(df, results)
                    if score >= 80:
                        st.markdown(f'<div class="health-excellent"><h2>🏆 {score}/100</h2><p>Excellent! Keep it up.</p></div>', unsafe_allow_html=True)
                    elif score >= 60:
                        st.markdown(f'<div class="health-good"><h2>⚠️ {score}/100</h2><p>Good - Some improvements needed.</p></div>', unsafe_allow_html=True)
                    else:
                        st.markdown(f'<div class="health-poor"><h2>🚨 {score}/100</h2><p>Attention Required!</p></div>', unsafe_allow_html=True)
                
                with col2:
                    complaint_count = len(results['complaints'][0])
                    st.metric("Complaining Customers", complaint_count, delta=f"{'🔴 Call Today' if complaint_count > 0 else '✅ None'}")
                
                st.markdown("---")
                
                # Complaints Table
                if complaint_count > 0:
                    st.subheader("🚨 Complaints Detected")
                    st.dataframe(results['complaints'][0], use_container_width=True)
                else:
                    st.success("✅ No complaints detected in your data")
                
                # Action Plan
                st.markdown("---")
                st.subheader("🎯 Your Action Plan")
                st.markdown(generate_action_plan(df, results))
            
            with tab2:
                st.dataframe(df, use_container_width=True)
            
            with tab3:
                st.info("Ask: 'Which customers are complaining?' or 'What should I focus on?'")
    
    else:
        st.info("Upload a file to get started. Supports: CSV, Excel, PDF, JPG, PNG")

if __name__ == "__main__":
    main()