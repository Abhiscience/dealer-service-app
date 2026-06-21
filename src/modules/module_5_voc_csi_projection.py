# Module 5: VOC to CSI/NPS Projection Analyzer
# Predicts customer dissatisfaction before scores are submitted

import pandas as pd
from typing import Tuple, Dict, List, Optional
import yaml
from pathlib import Path
from datetime import datetime


def load_rules() -> Dict:
    """Load business rules from config/rules.yaml"""
    rules_path = Path(__file__).parent.parent.parent / "config" / "rules.yaml"
    with open(rules_path, 'r') as f:
        return yaml.safe_load(f)['voc_csi']


def calculate_csi_risk_score(row: pd.Series, rules: Dict) -> Tuple[str, float]:
    """
    Calculate CSI risk level based on VOC signals and history.
    
    Returns: (risk_level, risk_score)
    """
    # Get previous CSI score (if available)
    prev_csi = row.get('previous_csi_score', row.get('last_csi_score', 10))
    prev_nps = row.get('previous_nps_score', row.get('last_nps_score', 10))
    prev_psf = row.get('previous_psf_score', row.get('last_psf_score', 10))
    
    # Get gap months (time since last visit)
    gap_months = row.get('gap_months_since_last_visit', 
                         row.get('months_since_last_visit', 0))
    
    # Get VOC signals
    voc_negative = row.get('voc_negative_flag', False) or row.get('has_complaint', False)
    voc_positive = row.get('voc_positive_flag', False) or row.get('has_praise', False)
    upsell_declined = row.get('upsell_declined', False) or row.get('declined_additional_work', False)
    
    risk_factors = []
    risk_score = 0
    
    # High CSI risk: prior low score + repeat complaint
    if prev_csi <= rules['low_previous_csi_threshold']:
        risk_factors.append('low_history')
        risk_score += 0.3
    
    # Retention gap: long absence
    if gap_months >= rules['retention_gap_months']:
        risk_factors.append('retention_risk')
        risk_score += 0.25
    
    # Strong negative VOC
    if voc_negative and not voc_positive:
        risk_factors.append('negative_voc')
        risk_score += 0.25
    
    # Mixed signals
    if voc_negative and voc_positive:
        risk_factors.append('mixed_signals')
        risk_score += 0.15
    
    # Upsell declined + complaint = trust issue
    if upsell_declined and voc_negative:
        risk_factors.append('trust_issue')
        risk_score += 0.3
    
    # Determine risk level
    if 'trust_issue' in risk_factors or ('low_history' in risk_factors and 'retention_risk' in risk_factors):
        return ('high', risk_score)
    elif 'low_history' in risk_factors:
        return ('high', risk_score)
    elif 'negative_voc' in risk_factors:
        return ('medium', risk_score)
    elif 'mixed_signals' in risk_factors or 'retention_risk' in risk_factors:
        return ('medium', risk_score)
    else:
        return ('low', risk_score)


def generate_recommended_action(row: pd.Series, risk_level: str, rules: Dict) -> Tuple[str, str]:
    """
    Generate recommended action and priority for CSI risk.
    
    Returns: (recommended_action, action_priority)
    """
    customer_id = row.get('customer_id', row.get('customer_number', 'UNKNOWN'))
    job_card_id = row.get('job_card_id', row.get('ro_number', 'UNKNOWN'))
    advisor_name = row.get('advisor_name', 'UNKNOWN')
    gap_months = row.get('gap_months_since_last_visit', 0)
    prev_csi = row.get('previous_csi_score', 10)
    
    # High CSI risk conditions
    voc_negative = row.get('voc_negative_flag', False) or row.get('has_complaint', False)
    
    if risk_level == 'high':
        # Check for repeat visit + complaint (highest priority)
        is_repeat = row.get('is_repeat_visit', False) or row.get('repeat_visit_flag', False)
        psf_complaint = row.get('psf_complaint', False) or row.get('has_psf_complaint', False)
        
        if is_repeat and psf_complaint:
            return (
                f"IMMEDIATE ACTION: Call customer {customer_id} today. Prior CSI {prev_csi}/10, "
                f"repeat complaint, not returned in {gap_months} months. "
                f"Assign to service manager — not advisor. Offer complimentary service check-in.",
                'Immediate'
            )
        elif voc_negative:
            return (
                f"Call customer {customer_id} within 24 hours. Negative VOC on RO {job_card_id} — "
                f"likely to submit low score. Advisor {advisor_name} should not make this call. "
                f"Escalate to supervisor.",
                'Immediate'
            )
        elif gap_months >= rules['retention_gap_months']:
            return (
                f"Retention alert for customer {customer_id}. Not returned in {gap_months} months "
                f"with negative history. Send retention offer: complimentary health check or loyalty discount. "
                f"Do not wait for next visit.",
                'This Week'
            )
    
    # Medium CSI risk
    if risk_level == 'medium':
        mixed = row.get('mixed_signals', False)
        if mixed:
            return (
                f"Schedule follow-up call for customer {customer_id} within 48 hours. "
                f"Mixed signals — complaint logged but history is neutral. "
                f"Advisor {advisor_name} to call and confirm satisfaction.",
                'This Week'
            )
        else:
            return (
                f"Flag for service manager review. Customer {customer_id} declined upsell and "
                f"has a complaint — possible trust issue with advisor {advisor_name}. "
                f"Do not push further. Focus on resolution.",
                'This Week'
            )
    
    # Low risk
    return (
        f"Monitor customer {customer_id}. No immediate CSI risk detected.",
        'Monitor'
    )


def generate_explanation(risk_level: str, risk_factors: List[str], row: pd.Series) -> str:
    """Generate plain English explanation for the risk level."""
    if risk_level == 'high':
        if 'low_history' in risk_factors and 'retention_risk' in risk_factors:
            return "Customer with low previous CSI score has not returned in 9+ months — highest retention risk."
        elif 'trust_issue' in risk_factors:
            return "Customer declined upsell and registered complaint — trust issue with service advisor."
        else:
            return "Customer has concerning history and/or negative feedback — high CSI risk."
    elif risk_level == 'medium':
        if 'mixed_signals' in risk_factors:
            return "Customer has both positive and negative signals — mixed satisfaction."
        else:
            return "Customer has either negative feedback or long absence — medium risk."
    else:
        return "Customer shows no immediate CSI risk factors."


def analyze_voc_csi_projection(
    voc_df: pd.DataFrame,
    source_file_name: str = "uploaded_file.csv",
    source_sheet_name: str = "Sheet1"
) -> pd.DataFrame:
    """
    Main analysis function for VOC to CSI/NPS Projection module.
    
    Args:
        voc_df: DataFrame with VOC data and customer history
        source_file_name: Name of source file for traceability
        source_sheet_name: Sheet name for traceability
    
    Returns:
        DataFrame with CSI risk classifications and recommended actions
    """
    rules = load_rules()
    
    # Initialize output columns
    results = []
    
    for idx, row in voc_df.iterrows():
        risk_level, risk_score = calculate_csi_risk_score(row, rules)
        action, priority = generate_recommended_action(row, risk_level, rules)
        
        results.append({
            'csi_risk_level': risk_level,
            'risk_score': risk_score,
            'recommended_action': action,
            'action_priority': priority,
            'explanation': generate_explanation(risk_level, [], row)  # Will be enhanced
        })
    
    result_df = voc_df.copy()
    for col in ['csi_risk_level', 'risk_score', 'recommended_action', 'action_priority', 'explanation']:
        result_df[col] = [r[col] for r in results]
    
    # Filter to flagged records (high + medium risk)
    flagged_df = result_df[result_df['csi_risk_level'].isin(['high', 'medium'])].copy()
    
    # Regenerate explanations with risk factors
    if not flagged_df.empty:
        risk_factors_map = {
            'high': ['high_risk'],
            'medium': ['medium_risk']
        }
        flagged_df['explanation'] = flagged_df['csi_risk_level'].apply(
            lambda x: generate_explanation(x, risk_factors_map.get(x, []), None)
        )
    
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
            'high_risk_customers': [],
            'medium_risk_customers': [],
            'low_risk_customers': [],
            'top_dissatisfaction_drivers': [],
            'problem_advisors': [],
            'retention_risk_count': 0,
            'revenue_at_risk': 0
        }
    
    # Count by risk level
    high_risk = len(flagged_df[flagged_df['csi_risk_level'] == 'high'])
    medium_risk = len(flagged_df[flagged_df['csi_risk_level'] == 'medium'])
    
    # Top dissatisfaction drivers (based on which columns are True)
    driver_cols = ['voc_negative_flag', 'has_complaint', 'psf_complaint', 
                   'upsell_declined', 'declined_additional_work', 'mixed_signals']
    
    driver_counts = {}
    for col in driver_cols:
        if col in flagged_df.columns:
            driver_counts[col] = int(flagged_df[col].sum())
    
    # Advisors with most high-risk customers
    if 'advisor_name' in flagged_df.columns:
        high_risk_df = flagged_df[flagged_df['csi_risk_level'] == 'high']
        advisor_risks = high_risk_df.groupby('advisor_name').size().sort_values(ascending=False)
        problem_advisors = [
            {'advisor': adv, 'high_risk_count': int(cnt)}
            for adv, cnt in advisor_risks.items()
        ]
    else:
        problem_advisors = []
    
    # Retention risk customers
    retention_risk = 0
    if 'gap_months_since_last_visit' in flagged_df.columns:
        retention_risk = int((flagged_df['gap_months_since_last_visit'] >= rules['retention_gap_months']).sum())
    
    # Revenue at risk (placeholder calculation)
    if 'job_value' in flagged_df.columns:
        revenue_at_risk = float(flagged_df['job_value'].sum())
    else:
        revenue_at_risk = high_risk * 200 + medium_risk * 100
    
    return {
        'high_risk_customers': high_risk,
        'medium_risk_customers': medium_risk,
        'low_risk_customers': 0,
        'top_dissatisfaction_drivers': sorted(driver_counts.items(), key=lambda x: x[1], reverse=True)[:5],
        'problem_advisors': problem_advisors,
        'retention_risk_count': retention_risk,
        'revenue_at_risk': revenue_at_risk
    }


def generate_strategic_next_steps(flagged_df: pd.DataFrame, pattern_summary: Dict, rules: Dict) -> Dict:
    """
    Generate strategic next steps at 7-day, 30-day, and 90-day horizons.
    """
    high_count = pattern_summary.get('high_risk_customers', 0)
    
    return {
        'seven_days': f"Call all {high_count} High CSI risk customers; log outcomes and "
                      f"update CSI intervention tracker.",
        'thirty_days': "Run advisor-level debrief on dissatisfaction drivers; "
                       "address top 2 themes in process.",
        'ninety_days': f"Set monthly CSI risk intervention target; build feedback-to-action "
                       f"loop so VOC findings feed into advisor coaching."
    }