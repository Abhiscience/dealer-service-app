# Module 4: TAT and Service Mix Gap Analyzer
# Identifies service categories and advisors missing delivery promises

import pandas as pd
from typing import Tuple, Dict, List, Optional
import yaml
from pathlib import Path


def load_rules() -> Dict:
    """Load business rules from config/rules.yaml"""
    rules_path = Path(__file__).parent.parent.parent / "config" / "rules.yaml"
    with open(rules_path, 'r') as f:
        return yaml.safe_load(f)['tat_gap']


def calculate_delay_hours(promised_hours: float, actual_hours: float) -> float:
    """Calculate delay hours (actual - promised)."""
    if pd.isna(actual_hours) or pd.isna(promised_hours):
        return 0
    return max(0, actual_hours - promised_hours)


def classify_tat_status(row: pd.Series, rules: Dict) -> Tuple[str, str, str]:
    """
    Classify TAT (Turn-Around-Time) status.
    
    Returns: (status, recommended_action, action_priority)
    """
    job_card_id = row.get('job_card_id', 'UNKNOWN')
    customer_id = row.get('customer_id', 'UNKNOWN')
    advisor_name = row.get('advisor_name', 'UNKNOWN')
    service_type = row.get('service_type', row.get('service_category', 'Unknown'))
    delay_hours = row.get('delay_hours', 0)
    is_repeat_visit = row.get('is_repeat_visit', False) or row.get('repeat_visit_flag', False)
    
    # Calculate delay rate for chronic pattern detection
    category = str(service_type).lower()
    
    # Red status: Delay + repeat visit OR standard delay (per rules, both use red_delay_hours: 2)
    if delay_hours >= rules['red_delay_hours']:
        if is_repeat_visit:
            return (
                'red_repeat',
                f"URGENT: RO {job_card_id} is a repeat visit with {delay_hours}h delay. "
                f"Customer {customer_id} has experienced back-to-back service failures. "
                f"Call customer proactively before they complain.",
                'Immediate'
            )
        else:
            return (
                'red_delay',
                f"Advisor {advisor_name} must contact customer for RO {job_card_id}. "
                f"Delivery was {delay_hours}h late. Log reason and close with customer acknowledgment.",
                'Immediate'
            )
    
    # Chronic pattern detection (category-wide delay rate)
    service_type_key = row.get('service_type', row.get('service_category', '')).lower()
    if row.get('category_delay_rate', 0) >= rules['chronic_delay_rate']:
        return (
            'chronic_pattern',
            f"PROCESS ALERT: {service_type_key} has a {row.get('category_delay_rate', 0)*100:.1f}% delay rate this period — "
            f"above the {rules['chronic_delay_rate']*100}% chronic threshold. "
            f"Schedule workshop process review for this service category this week.",
            'Immediate'
        )
    
    # Amber: near-miss but approaching threshold
    if delay_hours > 0:
        return (
            'amber_delay',
            f"Monitor RO {job_card_id}. Delay is {delay_hours}h — below Red threshold but approaching. "
            f"Confirm customer is satisfied before marking closed.",
            'This Week'
        )
    
    return ('on_time', "No delay detected.", 'Monitor')


def generate_explanation(status: str, row: pd.Series) -> str:
    """Generate plain English explanation."""
    delay = row.get('delay_hours', 0)
    explanations = {
        'red_repeat': f"Repeat customer experienced {delay}h delay — high risk of escalation.",
        'red_delay': f"Delivery was {delay}h late, missing promised time window.",
        'amber_delay': f"Minor delay of {delay}h — monitor customer satisfaction.",
        'chronic_pattern': f"Service category has chronic delay pattern.",
        'on_time': f"Job completed on time."
    }
    return explanations.get(status, f"TAT status assessed: {status}.")


def analyze_tat_and_service_mix(
    jobs_df: pd.DataFrame,
    source_file_name: str = "uploaded_file.csv",
    source_sheet_name: str = "Sheet1"
) -> pd.DataFrame:
    """
    Main analysis function for TAT and Service Mix Gap module.
    
    Args:
        jobs_df: DataFrame with job card data including promised vs actual times
        source_file_name: Name of source file for traceability
        source_sheet_name: Sheet name for traceability
    
    Returns:
        DataFrame with TAT classifications and recommended actions
    """
    rules = load_rules()
    
    # Identify promised hours column
    promised_col = None
    for col in ['promised_hours', 'promised_delivery_hours', 'delivery_promise_hours', 'tat_promised']:
        if col in jobs_df.columns:
            promised_col = col
            break
    
    # Identify actual hours column
    actual_col = None
    for col in ['actual_hours', 'actual_completion_hours', 'completion_hours', 'tat_actual']:
        if col in jobs_df.columns:
            actual_col = col
            break
    
    # If neither column exists, try to calculate from dates
    if promised_col is None or actual_col is None:
        if 'promised_completion_date' in jobs_df.columns and 'actual_completion_date' in jobs_df.columns:
            jobs_df['promised_hours'] = 24  # Default to 1 day
            jobs_df['actual_hours'] = (
                pd.to_datetime(jobs_df['actual_completion_date']) - 
                pd.to_datetime(jobs_df['promised_completion_date'])
            ).dt.total_seconds() / 3600
            promised_col = 'promised_hours'
            actual_col = 'actual_hours'
    
    if promised_col is None:
        promised_col = 'promised_hours'
    if actual_col is None:
        actual_col = 'actual_hours'
    
    # Calculate delay hours
    jobs_df['delay_hours'] = jobs_df.apply(
        lambda row: calculate_delay_hours(
            row.get(promised_col, 0),
            row.get(actual_col, 0)
        ), axis=1
    )
    
    # Calculate category delay rates for chronic pattern detection
    if 'service_type' in jobs_df.columns:
        category_delays = jobs_df.groupby('service_type')['delay_hours'].apply(
            lambda x: (x > 0).sum() / len(x) if len(x) > 0 else 0
        )
        jobs_df['category_delay_rate'] = jobs_df['service_type'].map(category_delays)
    elif 'service_category' in jobs_df.columns:
        category_delays = jobs_df.groupby('service_category')['delay_hours'].apply(
            lambda x: (x > 0).sum() / len(x) if len(x) > 0 else 0
        )
        jobs_df['category_delay_rate'] = jobs_df['service_category'].map(category_delays)
    
    # Ensure repeat visit columns
    if 'is_repeat_visit' not in jobs_df.columns:
        jobs_df['is_repeat_visit'] = False
    
    # Classify each job
    classifications = []
    for idx, row in jobs_df.iterrows():
        status, action, priority = classify_tat_status(row, rules)
        classifications.append({
            'tat_status': status,
            'recommended_action': action,
            'action_priority': priority,
            'explanation': generate_explanation(status, row)
        })
    
    result_df = jobs_df.copy()
    for col in ['tat_status', 'recommended_action', 'action_priority', 'explanation']:
        result_df[col] = [c[col] for c in classifications]
    
    # Filter to flagged records only (red, amber, chronic)
    flagged_mask = result_df['tat_status'].isin(['red_delay', 'red_repeat', 'amber_delay', 'chronic_pattern'])
    flagged_df = result_df[flagged_mask].copy()
    
    # Add traceability
    flagged_df['source_file_name'] = source_file_name
    flagged_df['source_sheet_name'] = source_sheet_name
    flagged_df['source_row_number'] = flagged_df.index + 1
    
    return flagged_df


def generate_pattern_action_plan(flagged_df: pd.DataFrame, rules: Dict) -> Dict:
    """
    Generate pattern-level action plan from analysis results.
    """
    if flagged_df.empty:
        return {
            'delayed_service_categories': [],
            'problem_advisors': [],
            'chronic_categories': [],
            'peak_delay_periods': []
        }
    
    # Service categories ranked by delay frequency
    service_col = 'service_type' if 'service_type' in flagged_df.columns else 'service_category'
    
    if service_col in flagged_df.columns:
        service_delays = flagged_df[flagged_df['tat_status'].isin(['red_delay', 'red_repeat'])].groupby(service_col).size()
        service_delays = service_delays.sort_values(ascending=False)
        delayed_services = [
            {'category': svc, 'delay_count': int(cnt)}
            for svc, cnt in service_delays.items()
        ]
    else:
        delayed_services = []
    
    # Advisors with highest Red TAT rate
    if 'advisor_name' in flagged_df.columns:
        problem_advisors = flagged_df[flagged_df['tat_status'].isin(['red_delay', 'red_repeat'])].groupby('advisor_name').size()
        problem_advisors = problem_advisors.sort_values(ascending=False)
        top_advisors = [
            {'advisor': adv, 'red_tat_count': int(cnt)}
            for adv, cnt in problem_advisors.items()
        ]
    else:
        top_advisors = []
    
    # Chronic delay categories
    chronic_cats = []
    if 'category_delay_rate' in flagged_df.columns:
        chronic = flagged_df[flagged_df['tat_status'] == 'chronic_pattern'][service_col].unique()
        chronic_cats = list(chronic)
    
    # Peak delay periods (if date data available)
    peak_periods = []
    if 'completion_date' in flagged_df.columns:
        flagged_df['completion_date'] = pd.to_datetime(flagged_df['completion_date'])
        daily_delays = flagged_df.groupby(flagged_df['completion_date'].dt.date).size()
        peak_periods = [
            {'date': str(date), 'delay_count': int(cnt)}
            for date, cnt in daily_delays.nlargest(3).items()
        ]
    
    return {
        'delayed_service_categories': delayed_services,
        'problem_advisors': top_advisors,
        'chronic_categories': chronic_cats,
        'peak_delay_periods': peak_periods
    }


def generate_strategic_next_steps(flagged_df: pd.DataFrame, pattern_summary: Dict, rules: Dict) -> Dict:
    """
    Generate strategic next steps at 7-day, 30-day, and 90-day horizons.
    """
    chronic_count = len(pattern_summary.get('chronic_categories', []))
    
    return {
        'seven_days': f"Call all Red-TAT customers from this period; log outcomes. "
                      f"{pattern_summary.get('delayed_service_categories', [])[:5]} categories affected.",
        'thirty_days': f"Review promised delivery times for {chronic_count} chronic delay service categories — "
                       f"set more realistic commitments.",
        'ninety_days': f"Redesign workshop flow for top chronic delay service types; "
                       f"set monthly TAT compliance target."
    }