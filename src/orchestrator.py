# Unified Orchestrator for Dealer Aftersales Intelligence Copilot
# Routes data to appropriate modules and aggregates results

import pandas as pd
from typing import Dict, List, Optional, Tuple
from pathlib import Path
import sys

# Add src to path for module imports
sys.path.insert(0, str(Path(__file__).parent))

from modules.module_1_bill_vs_demand import analyze_bill_vs_demand, generate_pattern_action_plan as m1_pattern, generate_strategic_next_steps as m1_strategic
from modules.module_2_parts_stock_health import analyze_parts_stock, generate_pattern_action_plan as m2_pattern, generate_strategic_next_steps as m2_strategic
from modules.module_3_accidental_productivity import analyze_accidental_productivity, generate_pattern_action_plan as m3_pattern, generate_strategic_next_steps as m3_strategic
from modules.module_4_tat_service_mix import analyze_tat_and_service_mix, generate_pattern_action_plan as m4_pattern, generate_strategic_next_steps as m4_strategic
from modules.module_5_voc_csi_projection import analyze_voc_csi_projection, generate_pattern_action_plan as m5_pattern, generate_strategic_next_steps as m5_strategic


# Module configuration with detection logic
MODULE_DETECTION = {
    'bill_vs_demand': [
        'demand_description', 'billing_item_description', 'demand_amount', 'billed_amount',
        'job_card_id', 'repair_description', 'service_description'
    ],
    'parts_stock_health': [
        'part_description', 'part_name', 'current_stock', 'stock_quantity', 
        'quantity_on_hand', 'parts_description'
    ],
    'accidental_productivity': [
        'bay_id', 'technician_name', 'parts_wait_hours', 'approval_wait_hours',
        'estimated_hours', 'actual_hours', 'accidental_job_flag', 'service_type',
        'workshop_type', 'job_card_id'
    ],
    'tat_service_mix': [
        'promised_hours', 'actual_hours', 'tat_promised', 'tat_actual',
        'delivery_promise_hours', 'completion_hours', 'service_type', 'advisor_name',
        'customer_id', 'promised_completion_date'
    ],
    'voc_csi_projection': [
        'customer_id', 'voc_negative_flag', 'voc_positive_flag', 'previous_csi_score',
        'previous_nps_score', 'gap_months_since_last_visit', 'upsell_declined',
        'has_complaint', 'previous_psf_score'
    ]
}


def detect_module(df: pd.DataFrame) -> Tuple[str, float]:
    """
    Detect which module this data belongs to based on column presence.
    Returns: (module_name, confidence_score)
    """
    scores = {}
    
    for module_name, columns in MODULE_DETECTION.items():
        matched = sum(1 for col in columns if col in df.columns)
        scores[module_name] = matched / len(columns) if len(columns) > 0 else 0
    
    best_module = max(scores, key=scores.get)
    return best_module, scores[best_module]


def run_module(module_name: str, df: pd.DataFrame, source_file: str, source_sheet: str = "Sheet1") -> pd.DataFrame:
    """
    Run a specific module analysis on the dataframe.
    
    Args:
        module_name: Name of module to run
        df: Input DataFrame
        source_file: Source file name for traceability
        source_sheet: Sheet name for traceability
    
    Returns:
        DataFrame with analysis results
    """
    if module_name == 'bill_vs_demand':
        # For bill vs demand, we need to split into demand and billing frames
        # Assuming the data has both in one frame
        demand_df = df.copy()
        billing_df = df.copy()  # Simplified - real implementation would separate
        return analyze_bill_vs_demand(demand_df, billing_df, source_file, source_sheet)
    
    elif module_name == 'parts_stock_health':
        return analyze_parts_stock(df, source_file, source_sheet)
    
    elif module_name == 'accidental_productivity':
        return analyze_accidental_productivity(df, source_file, source_sheet)
    
    elif module_name == 'tat_service_mix':
        return analyze_tat_and_service_mix(df, source_file, source_sheet)
    
    elif module_name == 'voc_csi_projection':
        return analyze_voc_csi_projection(df, source_file, source_sheet)
    
    return pd.DataFrame()


def generate_module_action_plan(module_name: str, flagged_df: pd.DataFrame, rules: Dict = None) -> Dict:
    """Generate pattern-level action plan for a module."""
    import yaml
    if rules is None:
        rules_path = Path(__file__).parent.parent / "config" / "rules.yaml"
        with open(rules_path, 'r') as f:
            rules = yaml.safe_load(f)
    
    if flagged_df.empty:
        if module_name == 'bill_vs_demand':
            return {'top_leakage_categories': [], 'top_advisors_leakage': [], 'chronic_categories': [], 'total_recoverable_revenue': 0}
        elif module_name == 'parts_stock_health':
            return {'dead_stock_value': 0, 'under_ordered_parts': [], 'stockout_risk_parts': []}
        elif module_name == 'accidental_productivity':
            return {'bay_productivity_ranking': [], 'bottleneck_distribution': {}, 'estimated_revenue_loss': 0}
        elif module_name == 'tat_service_mix':
            return {'delayed_service_categories': [], 'problem_advisors': [], 'chronic_categories': []}
        elif module_name == 'voc_csi_projection':
            return {'high_risk_customers': 0, 'medium_risk_customers': 0, 'top_dissatisfaction_drivers': []}
    
    if module_name == 'bill_vs_demand':
        from modules.module_1_bill_vs_demand import load_rules as m1_load
        return m1_pattern(flagged_df, m1_load())
    elif module_name == 'parts_stock_health':
        from modules.module_2_parts_stock_health import load_rules as m2_load
        return m2_pattern(flagged_df, m2_load())
    elif module_name == 'accidental_productivity':
        from modules.module_3_accidental_productivity import load_rules as m3_load
        return m3_pattern(flagged_df, m3_load())
    elif module_name == 'tat_service_mix':
        from modules.module_4_tat_service_mix import load_rules as m4_load
        return m4_pattern(flagged_df, m4_load())
    elif module_name == 'voc_csi_projection':
        from modules.module_5_voc_csi_projection import load_rules as m5_load
        return m5_pattern(flagged_df, m5_load())
    
    return {}


def generate_module_strategic_next_steps(module_name: str, flagged_df: pd.DataFrame, pattern_summary: Dict) -> Dict:
    """Generate strategic next steps for a module."""
    if module_name == 'bill_vs_demand':
        from modules.module_1_bill_vs_demand import load_rules as m1_load
        return m1_strategic(flagged_df, pattern_summary, m1_load())
    elif module_name == 'parts_stock_health':
        from modules.module_2_parts_stock_health import load_rules as m2_load
        return m2_strategic(flagged_df, pattern_summary, m2_load())
    elif module_name == 'accidental_productivity':
        from modules.module_3_accidental_productivity import load_rules as m3_load
        return m3_strategic(flagged_df, pattern_summary, m3_load())
    elif module_name == 'tat_service_mix':
        from modules.module_4_tat_service_mix import load_rules as m4_load
        return m4_strategic(flagged_df, pattern_summary, m4_load())
    elif module_name == 'voc_csi_projection':
        from modules.module_5_voc_csi_projection import load_rules as m5_load
        return m5_strategic(flagged_df, pattern_summary, m5_load())
    
    return {'seven_days': '', 'thirty_days': '', 'ninety_days': ''}


def run_all_modules(data: Dict[str, pd.DataFrame], source_files: Dict[str, str]) -> Dict:
    """
    Run all enabled modules on provided data.
    
    Args:
        data: Dict mapping module names to their input DataFrames
        source_files: Dict mapping module names to source file names
    
    Returns:
        Dict with results for each module
    """
    results = {}
    
    for module_name in ['bill_vs_demand', 'parts_stock_health', 'accidental_productivity', 
                        'tat_service_mix', 'voc_csi_projection']:
        if module_name in data and not data[module_name].empty:
            flagged_df = run_module(module_name, data[module_name], source_files.get(module_name, "unknown"))
            pattern_plan = generate_module_action_plan(module_name, flagged_df)
            strategic = generate_module_strategic_next_steps(module_name, flagged_df, pattern_plan)
            
            results[module_name] = {
                'flagged_records': flagged_df,
                'pattern_action_plan': pattern_plan,
                'strategic_next_steps': strategic,
                'record_count': len(flagged_df)
            }
        else:
            results[module_name] = {
                'flagged_records': pd.DataFrame(),
                'pattern_action_plan': {},
                'strategic_next_steps': {},
                'record_count': 0
            }
    
    return results