# Module 3: Accidental Job Productivity Analyzer
# Analyzes bodyshop bay time conversion to billed throughput, identifies bottlenecks

import pandas as pd
import re
from typing import Tuple, Dict, List, Optional
import yaml
from pathlib import Path


# Keywords that indicate accidental/bodyshop jobs
ACCIDENTAL_KEYWORDS = [
    'accidental', 'bodyshop', 'body shop', 'insurance repair', 
    'collision repair', 'accident repair'
]


def load_rules() -> Dict:
    """Load business rules from config/rules.yaml"""
    rules_path = Path(__file__).parent.parent.parent / "config" / "rules.yaml"
    with open(rules_path, 'r') as f:
        return yaml.safe_load(f)['accidental_productivity']


def derive_accidental_job_flag(row: pd.Series) -> bool:
    """
    Derive accidental_job_flag using priority order.
    See Note 1 in the project instructions.
    """
    # 1. Raw column exists
    if 'accidental_job_flag' in row.index and not pd.isna(row.get('accidental_job_flag')):
        return bool(row.get('accidental_job_flag'))
    
    # 2. service_type contains accidental keywords
    service_type = str(row.get('service_type', '')).lower()
    for keyword in ACCIDENTAL_KEYWORDS:
        if keyword in service_type:
            return True
    
    # 3. service_category matches keywords
    service_category = str(row.get('service_category', '')).lower()
    for keyword in ACCIDENTAL_KEYWORDS:
        if keyword in service_category:
            return True
    
    # 4. workshop_type is bodyshop or accidental
    workshop_type = str(row.get('workshop_type', '')).lower()
    if 'bodyshop' in workshop_type or 'accidental' in workshop_type:
        return True
    
    # 5. None match
    return False


def classify_productivity_issue(row: pd.Series, rules: Dict) -> Tuple[str, str, str]:
    """
    Classify productivity issues for accidental jobs.
    
    Returns: (issue_type, recommended_action, action_priority)
    """
    job_card_id = row.get('job_card_id', 'UNKNOWN')
    bay_id = row.get('bay_id', 'UNKNOWN')
    technician_name = row.get('technician_name', 'UNKNOWN')
    
    # Check for severe TAT delay first
    estimated_hours = row.get('estimated_hours', 0)
    actual_hours = row.get('actual_hours', 0)
    
    if estimated_hours > 0:
        tat_delay_pct = (actual_hours - estimated_hours) / estimated_hours if actual_hours > estimated_hours else 0
        if tat_delay_pct > rules['severe_cycle_delay_pct']:
            return (
                'severe_tat_delay',
                f"TAT breach on job {job_card_id}: estimated {estimated_hours}h, actual {actual_hours}h. "
                f"Review job plan with bodyshop supervisor today.",
                'Immediate'
            )
    
    # Check for parts wait
    if row.get('parts_wait_hours', 0) > 0:
        return (
            'parts_wait',
            f"Investigate parts supply for bay {bay_id}. Job {job_card_id} lost "
            f"{row.get('parts_wait_hours')} hours to parts wait. Check parts pre-ordering process "
            f"for accidental jobs.",
            'This Week'
        )
    
    # Check for approval wait
    if row.get('approval_wait_hours', 0) > 0:
        approval_delay = row.get('approval_wait_hours', 0)
        return (
            'approval_wait',
            f"Escalate insurance approval process for job {job_card_id}. "
            f"Approval delay of {approval_delay} hours is reducing bay throughput. "
            f"Assign dedicated insurance follow-up contact.",
            'This Week'
        )
    
    # Check for rework
    if row.get('rework_flag', False) or row.get('is_rework', False):
        return (
            'rework',
            f"Quality review required for job {job_card_id}. Rework detected — "
            f"identify root cause and assign corrective action to technician {technician_name}.",
            'This Week'
        )
    
    # Check for low bay productivity
    vehicles_per_bay = row.get('vehicles_per_bay_this_month', 0)
    if vehicles_per_bay > 0 and vehicles_per_bay < rules['low_bay_productivity']:
        return (
            'low_bay_productivity',
            f"Bay {bay_id} productivity is {vehicles_per_bay} vehicles/bay this month — below threshold of 10. "
            f"Schedule capacity utilization review with bodyshop manager.",
            'This Month'
        )
    
    return ('normal', "No specific action needed.", 'Monitor')


def generate_explanation(issue_type: str, row: pd.Series) -> str:
    """Generate plain English explanation for the issue."""
    explanations = {
        'severe_tat_delay': f"Job took significantly longer than estimated, causing bay inefficiency.",
        'parts_wait': f"Parts were not available when needed, causing idle bay time.",
        'approval_wait': f"Insurance approval process delayed the job start.",
        'rework': f"Job had quality issues requiring re-work.",
        'low_bay_productivity': f"Bay throughput is below target, indicating underutilized capacity.",
        'normal': f"Job completed within normal parameters."
    }
    return explanations.get(issue_type, "Productivity assessment completed.")


def analyze_accidental_productivity(
    jobs_df: pd.DataFrame,
    source_file_name: str = "uploaded_file.csv",
    source_sheet_name: str = "Sheet1"
) -> pd.DataFrame:
    """
    Main analysis function for Accidental Job Productivity module.
    
    Args:
        jobs_df: DataFrame with job card data
        source_file_name: Name of source file for traceability
        source_sheet_name: Sheet name for traceability
    
    Returns:
        DataFrame with classified productivity issues and recommended actions
    """
    rules = load_rules()
    
    # Ensure accidental_job_flag is derived
    if 'accidental_job_flag' not in jobs_df.columns:
        jobs_df['accidental_job_flag'] = jobs_df.apply(derive_accidental_job_flag, axis=1)
    
    # Filter for accidental jobs only
    accidental_jobs = jobs_df[jobs_df['accidental_job_flag'] == True].copy()
    
    if accidental_jobs.empty:
        # Try service_type column if accidental_job_flag wasn't found
        if 'service_type' in jobs_df.columns:
            mask = jobs_df['service_type'].str.lower().apply(
                lambda x: any(kw in str(x).lower() for kw in ACCIDENTAL_KEYWORDS)
            )
            accidental_jobs = jobs_df[mask].copy()
    
    if accidental_jobs.empty:
        return pd.DataFrame()
    
    # Ensure required columns exist
    for col in ['parts_wait_hours', 'approval_wait_hours', 'estimated_hours', 
                 'actual_hours', 'rework_flag', 'is_rework', 'vehicles_per_bay_this_month']:
        if col not in accidental_jobs.columns:
            accidental_jobs[col] = 0
    
    # Classify each job
    classifications = []
    for idx, row in accidental_jobs.iterrows():
        issue_type, action, priority = classify_productivity_issue(row, rules)
        classifications.append({
            'productivity_issue': issue_type,
            'recommended_action': action,
            'action_priority': priority,
            'explanation': generate_explanation(issue_type, row)
        })
    
    # Add results to dataframe
    result_df = accidental_jobs.copy()
    for col in ['productivity_issue', 'recommended_action', 'action_priority', 'explanation']:
        result_df[col] = [c[col] for c in classifications]
    
    # Add traceability
    result_df['source_file_name'] = source_file_name
    result_df['source_sheet_name'] = source_sheet_name
    result_df['source_row_number'] = result_df.index + 1
    
    return result_df


def generate_pattern_action_plan(flagged_df: pd.DataFrame, rules: Dict) -> Dict:
    """
    Generate pattern-level action plan from analysis results.
    
    Returns:
        Dict with productivity metrics and bottleneck analysis
    """
    if flagged_df.empty:
        return {
            'bay_productivity_ranking': [],
            'bottleneck_distribution': {},
            'estimated_revenue_loss': 0
        }
    
    # Bay productivity ranking (vehicles/bay)
    if 'bay_id' in flagged_df.columns and 'vehicles_per_bay_this_month' in flagged_df.columns:
        bay_perf = flagged_df.groupby('bay_id')['vehicles_per_bay_this_month'].first().sort_values(ascending=False)
        bay_ranking = [
            {'bay': bay, 'vehicles_per_bay': float(vpb)}
            for bay, vpb in bay_perf.items()
        ]
    else:
        bay_ranking = []
    
    # Bottleneck type distribution
    if 'productivity_issue' in flagged_df.columns:
        bottleneck_dist = flagged_df['productivity_issue'].value_counts().to_dict()
    else:
        bottleneck_dist = {}
    
    # Estimated revenue loss (placeholder - would need actual values)
    # Simplified: count delayed jobs * average job value
    delayed_jobs = len(flagged_df[flagged_df['productivity_issue'].isin(
        ['parts_wait', 'approval_wait', 'severe_tat_delay']
    )])
    
    return {
        'bay_productivity_ranking': bay_ranking,
        'bottleneck_distribution': bottleneck_dist,
        'estimated_revenue_loss': delayed_jobs * 500,  # Placeholder estimate
        'total_delayed_jobs': delayed_jobs
    }


def generate_strategic_next_steps(flagged_df: pd.DataFrame, pattern_summary: Dict, rules: Dict) -> Dict:
    """
    Generate strategic next steps at 7-day, 30-day, and 90-day horizons.
    """
    return {
        'seven_days': f"Resolve open approval-wait jobs; place parts pre-orders for pending bodyshop jobs. "
                      f"{pattern_summary.get('total_delayed_jobs', 0)} jobs currently delayed.",
        'thirty_days': "Introduce pre-authorization process with insurance companies; "
                       "set parts pre-ordering SOP for accidental jobs.",
        'ninety_days': f"Set bay productivity KPI at 10 vehicles/bay/month; "
                       f"review and reallocate bays based on throughput data."
    }