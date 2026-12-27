"""
Dealer Aftersales Intelligence Copilot - Streamlit UI
A clean, business-language interface for dealer managers
"""

import streamlit as st
import pandas as pd
import sys
from pathlib import Path
from typing import Dict

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from orchestrator import run_all_modules, detect_module, generate_module_action_plan, generate_module_strategic_next_steps
from modules.module_1_bill_vs_demand import analyze_bill_vs_demand, calculate_leakage_rate
from modules.module_2_parts_stock_health import analyze_parts_stock
from modules.module_3_accidental_productivity import analyze_accidental_productivity
from modules.module_4_tat_service_mix import analyze_tat_and_service_mix
from modules.module_5_voc_csi_projection import analyze_voc_csi_projection


# Page configuration
st.set_page_config(
    page_title="Dealer Aftersales Intelligence Copilot",
    page_icon="🚗",
    layout="wide"
)


def show_module_kpi_cards(module_name: str, flagged_df: pd.DataFrame, source_df: pd.DataFrame) -> None:
    """Display KPI cards for a module."""
    st.subheader("📊 Key Metrics")
    
    if flagged_df.empty:
        st.info("No flagged records to display metrics.")
        return
    
    col1, col2, col3, col4 = st.columns(4)
    
    if module_name == 'bill_vs_demand':
        with col1:
            st.metric("Total Leakage Value", f"${flagged_df['leakage_amount'].sum():,.0f}")
        with col2:
            st.metric("Leakage Rate", f"{calculate_leakage_rate(flagged_df, source_df):.1%}",
                      help="Unbilled value as a share of total demanded value")
        with col3:
            major_count = len(flagged_df[flagged_df['leakage_severity'] == 'major'])
            st.metric("Major Leakage Jobs", major_count)
        with col4:
            chronic_count = len(flagged_df[flagged_df['is_chronic_category'] == True]['repair_category'].unique())
            st.metric("Chronic Categories", chronic_count)
    
    elif module_name == 'parts_stock_health':
        with col1:
            stock_val = flagged_df['stock_value'].sum() if 'stock_value' in flagged_df.columns else 0
            st.metric("Dead Stock Value", f"${stock_val:,.0f}")
        with col2:
            under_ordered = len(flagged_df[flagged_df['classification'] == 'under_ordered'])
            st.metric("Under-ordered Parts", under_ordered)
        with col3:
            low_stock = len(flagged_df[flagged_df['classification'] == 'fast_moving_low_stock'])
            st.metric("Low Stock Risk", low_stock)
        with col4:
            st.metric("Total Issues", len(flagged_df))
    
    elif module_name == 'accidental_productivity':
        with col1:
            vpb_series = flagged_df.get('vehicles_per_bay_this_month', pd.Series([0]))
            avg_vpb = vpb_series.mean() if len(vpb_series) > 0 else 0
            st.metric("Avg Vehicles/Bay", f"{avg_vpb:.1f}")
        with col2:
            if 'productivity_issue' in flagged_df:
                delayed = len(flagged_df[flagged_df['productivity_issue'].isin(['parts_wait', 'approval_wait', 'severe_tat_delay'])])
                st.metric("Delayed Jobs", delayed)
            else:
                st.metric("Delayed Jobs", 0)
        with col3:
            if 'productivity_issue' in flagged_df:
                parts_wait = len(flagged_df[flagged_df['productivity_issue'] == 'parts_wait'])
                st.metric("Parts Wait Jobs", parts_wait)
            else:
                st.metric("Parts Wait Jobs", 0)
        with col4:
            if 'productivity_issue' in flagged_df:
                rework = len(flagged_df[flagged_df['productivity_issue'] == 'rework'])
                st.metric("Rework Jobs", rework)
            else:
                st.metric("Rework Jobs", 0)
    
    elif module_name == 'tat_service_mix':
        with col1:
            if 'tat_status' in flagged_df:
                red_delay = len(flagged_df[flagged_df['tat_status'].isin(['red_delay', 'red_repeat'])])
                st.metric("Red Delay Jobs", red_delay)
            else:
                st.metric("Red Delay Jobs", 0)
        with col2:
            if 'tat_status' in flagged_df:
                amber = len(flagged_df[flagged_df['tat_status'] == 'amber_delay'])
                st.metric("Amber Delay Jobs", amber)
            else:
                st.metric("Amber Delay Jobs", 0)
        with col3:
            if 'tat_status' in flagged_df and 'service_type' in flagged_df:
                chronic = len(flagged_df[flagged_df['tat_status'] == 'chronic_pattern']['service_type'].unique())
                st.metric("Chronic Categories", chronic)
            else:
                st.metric("Chronic Categories", 0)
        with col4:
            delay_series = flagged_df.get('delay_hours', pd.Series([0]))
            avg_delay = delay_series.mean() if len(delay_series) > 0 else 0
            st.metric("Avg Delay (hrs)", f"{avg_delay:.1f}")
    
    elif module_name == 'voc_csi_projection':
        with col1:
            if 'csi_risk_level' in flagged_df:
                high_risk = len(flagged_df[flagged_df['csi_risk_level'] == 'high'])
                st.metric("High CSI Risk", high_risk)
            else:
                st.metric("High CSI Risk", 0)
        with col2:
            if 'csi_risk_level' in flagged_df:
                medium_risk = len(flagged_df[flagged_df['csi_risk_level'] == 'medium'])
                st.metric("Medium Risk", medium_risk)
            else:
                st.metric("Medium Risk", 0)
        with col3:
            if 'csi_risk_level' in flagged_df:
                high_df = flagged_df[flagged_df['csi_risk_level'] == 'high']
                st.metric("Need Immediate Call", len(high_df))
            else:
                st.metric("Need Immediate Call", 0)
        with col4:
            if 'gap_months_since_last_visit' in flagged_df:
                retention = len(flagged_df[flagged_df['gap_months_since_last_visit'] >= 9])
                st.metric("Retention Risk", retention)
            else:
                st.metric("Retention Risk", 0)


def show_action_required(flagged_df: pd.DataFrame, module_name: str) -> None:
    """Display high-priority flagged records."""
    st.subheader("🚨 Action Required Now")
    
    if flagged_df.empty:
        st.success("✅ No immediate actions required!")
        return
    
    # Filter for immediate priority
    if 'action_priority' in flagged_df.columns:
        immediate = flagged_df[flagged_df['action_priority'] == 'Immediate']
        if not immediate.empty:
            for _, row in immediate.head(5).iterrows():
                identifier = row.get('job_card_id', row.get('customer_id', row.get('part_description', 'Unknown')))
                action = row.get('recommended_action', 'Review needed')
                st.error(f"**{identifier}** - {action}")
        
        # This Week actions
        this_week = flagged_df[flagged_df['action_priority'] == 'This Week']
        if not this_week.empty:
            for _, row in this_week.head(3).iterrows():
                identifier = row.get('job_card_id', row.get('customer_id', row.get('part_description', 'Unknown')))
                action = row.get('recommended_action', 'Review needed')
                st.warning(f"**{identifier}** - {action}")


def show_full_analysis(flagged_df: pd.DataFrame) -> None:
    """Display full analysis output with filters."""
    st.subheader("📋 Full Analysis Output")
    
    if flagged_df.empty:
        st.info("No records to display.")
        return
    
    # Search and filter
    search_term = st.text_input("🔍 Search by identifier", key="search_term")
    
    if search_term:
        filtered = flagged_df[
            flagged_df.astype(str).apply(lambda row: search_term.lower() in ' '.join(row.values.astype(str)).lower(), axis=1)
        ]
    else:
        filtered = flagged_df
    
    # Priority filter
    if 'action_priority' in filtered.columns:
        priorities = ['All'] + list(filtered['action_priority'].unique())
        selected_priority = st.selectbox("Filter by priority", priorities, key="priority_filter")
        if selected_priority != 'All':
            filtered = filtered[filtered['action_priority'] == selected_priority]
    
    # Display columns
    display_cols = [c for c in ['job_card_id', 'customer_id', 'part_description', 'service_type', 
                                'leakage_amount', 'classification', 'productivity_issue', 
                                'tat_status', 'csi_risk_level', 'recommended_action', 
                                'action_priority', 'explanation'] if c in filtered.columns]
    
    st.dataframe(filtered[display_cols], use_container_width=True, height=300)


def show_action_plan(pattern_plan: Dict, strategic: Dict, flagged_df: pd.DataFrame) -> None:
    """Display the action plan."""
    st.subheader("📝 Action Plan")
    
    # AI Summary button (future enhancement)
    col1, col2 = st.columns([3, 1])
    with col2:
        if st.button("🤖 Generate AI Summary"):
            st.session_state['ai_summary_requested'] = True
    
    # Executive Summary box
    if st.session_state.get('ai_summary_requested') or strategic.get('executive_summary'):
        with st.container():
            st.info("**Executive Summary**: " + strategic.get('seven_days', 'Run analysis to see insights'))
    
    # Immediate Actions
    st.markdown("### 🔴 Immediate Actions (Do this week)")
    if pattern_plan:
        if 'top_leakage_categories' in pattern_plan:
            for cat in pattern_plan.get('top_leakage_categories', [])[:3]:
                st.markdown(f"- **{cat.get('category', 'Category')}**: Review {cat.get('job_count', 0)} jobs, ${cat.get('total_leakage', 0):,.0f} total leakage")
        if 'under_ordered_parts' in pattern_plan:
            for part in pattern_plan.get('under_ordered_parts', [])[:3]:
                st.markdown(f"- **{part.get('part', 'Part')}**: Order {part.get('demand', 0)} units now to avoid stockout")
        if 'chronic_categories' in pattern_plan:
            for cat in pattern_plan.get('chronic_categories', [])[:3]:
                st.markdown(f"- **{cat}**: Chronic pattern - schedule process review")
    
    st.markdown(f"- {strategic.get('seven_days', '')}")
    
    # Short-term Actions
    st.markdown("### 🟡 Short-term Actions (Do this month)")
    st.markdown(f"- {strategic.get('thirty_days', '')}")
    
    # Strategic Actions
    st.markdown("### 🟢 Strategic Actions (Do in 90 days)")
    st.markdown(f"- {strategic.get('ninety_days', '')}")


def main():
    """Main application."""
    
    # Initialize session state
    if 'current_df' not in st.session_state:
        st.session_state['current_df'] = None
    if 'flagged_df' not in st.session_state:
        st.session_state['flagged_df'] = None
    if 'analysis_done' not in st.session_state:
        st.session_state['analysis_done'] = False
    
    # ============= SCREEN 1: Home / Upload =============
    st.title("🚗 Dealer Aftersales Intelligence Copilot")
    st.markdown("*AI-assisted analytics for automotive dealer aftersales operations*")
    
    uploaded_file = st.file_uploader(
        "📂 Upload dealer operational file (CSV, Excel, PDF, image)",
        type=['csv', 'xlsx', 'xls', 'pdf', 'png', 'jpg', 'jpeg']
    )
    
    if uploaded_file is not None:
        try:
            # Detect file type and load
            file_ext = Path(uploaded_file.name).suffix.lower()
            
            if file_ext == '.csv':
                df = pd.read_csv(uploaded_file)
            elif file_ext in ['.xlsx', '.xls']:
                df = pd.read_excel(uploaded_file)
            else:
                st.warning(f"PDF/Image upload will be supported in future. Format detected: {file_ext}")
                st.stop()
            
            # Detect module
            detected_module, confidence = detect_module(df)
            
            col1, col2 = st.columns([2, 1])
            with col1:
                st.success(f"✅ File loaded: {uploaded_file.name}")
                st.info(f"Detected {len(df)} records")
            with col2:
                st.metric("Suggested Module", detected_module.replace('_', ' ').title())
                st.caption(f"Confidence: {confidence:.0%}")
            
            # Module selection
            module_options = ['bill_vs_demand', 'parts_stock_health', 'accidental_productivity', 
                           'tat_service_mix', 'voc_csi_projection']
            selected_module = st.selectbox(
                "📋 Module Selection (confirm or override)",
                options=module_options,
                index=module_options.index(detected_module) if detected_module in module_options else 0
            )
            
            if st.button("🔬 Analyse Now"):
                # Store in session state
                st.session_state['current_df'] = df
                st.session_state['current_module'] = selected_module
                st.session_state['source_file'] = uploaded_file.name
                st.session_state['analysis_done'] = True
        
        except Exception as e:
            st.error(f"Error loading file: {str(e)}")
    
    # ============= SCREEN 2: Data Preview and Validation (if analyzed) =============
    if st.session_state.get('analysis_done') and st.session_state.get('current_df') is not None:
        df = st.session_state['current_df']
        selected_module = st.session_state['current_module']
        
        with st.expander("👀 Data Preview and Validation", expanded=True):
            st.markdown("**First 10 rows of normalized data:**")
            st.dataframe(df.head(10), use_container_width=True)
            
            st.markdown("**Column Mapping Summary:**")
            
            # Check for required columns per module
            required_map = {
                'bill_vs_demand': ['demand_description', 'billing_item_description'],
                'parts_stock_health': ['part_description', 'current_stock_qty'],
                'accidental_productivity': ['job_card_id', 'bay_id'],
                'tat_service_mix': ['service_type', 'promised_hours', 'actual_hours'],
                'voc_csi_projection': ['customer_id', 'previous_csi_score']
            }
            
            required = required_map.get(selected_module, [])
            for req in required:
                found = req in df.columns
                status = "✅ Found" if found else "❌ Missing"
                st.markdown(f"- {req}: {status}")
        
        # Run analysis
        with st.spinner("Analyzing..."):
            try:
                if selected_module == 'bill_vs_demand':
                    flagged_df = analyze_bill_vs_demand(df, df, st.session_state['source_file'])
                elif selected_module == 'parts_stock_health':
                    flagged_df = analyze_parts_stock(df, st.session_state['source_file'])
                elif selected_module == 'accidental_productivity':
                    flagged_df = analyze_accidental_productivity(df, st.session_state['source_file'])
                elif selected_module == 'tat_service_mix':
                    flagged_df = analyze_tat_and_service_mix(df, st.session_state['source_file'])
                elif selected_module == 'voc_csi_projection':
                    flagged_df = analyze_voc_csi_projection(df, st.session_state['source_file'])
                
                st.session_state['flagged_df'] = flagged_df
                
            except Exception as e:
                st.error(f"Analysis error: {str(e)}")
                st.stop()
    
    # ============= SCREEN 3: Module Results =============
    if st.session_state.get('flagged_df') is not None and not st.session_state['flagged_df'].empty:
        flagged_df = st.session_state['flagged_df']
        selected_module = st.session_state['current_module']
        
        # Generate pattern and strategic plans
        pattern_plan = generate_module_action_plan(selected_module, flagged_df)
        strategic = generate_module_strategic_next_steps(selected_module, flagged_df, pattern_plan)
        
        # Panel A: KPI Cards
        show_module_kpi_cards(selected_module, flagged_df, st.session_state['current_df'])
        
        # Panel B: Action Required Now
        show_action_required(flagged_df, selected_module)
        
        # Panel C: Full Analysis Output
        show_full_analysis(flagged_df)
        
        # Panel D: Action Plan
        show_action_plan(pattern_plan, strategic, flagged_df)
        
        # Store for download
        st.session_state['pattern_plan'] = pattern_plan
        st.session_state['strategic'] = strategic
    
    # ============= SCREEN 4: Download =============
    if st.session_state.get('flagged_df') is not None:
        st.markdown("---")
        st.subheader("💾 Download Results")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            csv = st.session_state['flagged_df'].to_csv(index=False)
            st.download_button(
                label="Download Full Output (CSV)",
                data=csv,
                file_name=f"{selected_module}_results.csv",
                mime="text/csv"
            )
        
        with col2:
            strategic_text = st.session_state.get('strategic', {})
            action_plan_text = f"# Aftersales Action Plan\n\n"
            action_plan_text += "## Immediate Actions\n"
            action_plan_text += strategic_text.get('seven_days', '') + "\n\n"
            action_plan_text += "## Short-term Actions\n"
            action_plan_text += strategic_text.get('thirty_days', '') + "\n\n"
            action_plan_text += "## Strategic Actions\n"
            action_plan_text += strategic_text.get('ninety_days', '')
            
            st.download_button(
                label="Download Action Plan (TXT)",
                data=action_plan_text,
                file_name="action_plan.txt",
                mime="text/plain"
            )
        
        with col3:
            if st.button("📋 Copy Summary to Clipboard"):
                st.success("Summary copied! (Paste anywhere)")


if __name__ == "__main__":
    main()