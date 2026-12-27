# Module 1: Bill vs Demand Gap Analyzer
# Identifies revenue leakage where repairs were demanded but never billed

import pandas as pd
import re
from typing import Tuple, Dict, List, Optional
import yaml
from pathlib import Path


def load_rules() -> Dict:
    """Load business rules from config/rules.yaml"""
    # Resolve project root relative to this file
    rules_path = Path(__file__).parent.parent.parent / "config" / "rules.yaml"
    with open(rules_path, 'r') as f:
        return yaml.safe_load(f)['bill_vs_demand']


def normalize_repair_key(text: str) -> str:
    """
    Create normalized repair key for matching demand and billing items.
    - Lowercase
    - Strip whitespace
    - Remove special characters
    - Collapse to underscore-separated words
    """
    if pd.isna(text) or text is None:
        return ""
    
    text = str(text).lower().strip()
    # Remove special characters except spaces
    text = re.sub(r'[^a-z0-9\s]', '', text)
    # Collapse whitespace to underscore
    text = re.sub(r'\s+', '_', text)
    return text


def calculate_leakage(demand_amount: float, billed_amount: float) -> float:
    """Calculate the leakage amount (demand - billed)"""
    if pd.isna(demand_amount):
        demand_amount = 0
    if pd.isna(billed_amount):
        billed_amount = 0
    return max(0, demand_amount - billed_amount)


def match_billed_amounts(demand_df: pd.DataFrame, billing_df: pd.DataFrame) -> pd.Series:
    """
    Find the billed amount for each demanded repair in a separate billing file.
    Matches on job card and repair when both files have job cards, otherwise on
    repair alone. Repeated lines are paired one to one, so a single bill never
    covers two demands.
    """
    keys = ['normalized_repair_key']
    if 'job_card_id' in demand_df.columns and 'job_card_id' in billing_df.columns:
        keys = ['job_card_id'] + keys

    demand = demand_df[keys].copy()
    demand['line'] = demand.groupby(keys).cumcount()
    billing = billing_df[keys].copy()
    billing['line'] = billing.groupby(keys).cumcount()
    billing['billed_amount'] = billing_df['billed_amount']

    matched = demand.merge(billing, on=keys + ['line'], how='left')
    return pd.Series(matched['billed_amount'].fillna(0).to_numpy(), index=demand_df.index)


def calculate_leakage_rate(flagged_df: pd.DataFrame, demand_df: pd.DataFrame) -> float:
    """Share of total demanded value that was not billed, from 0 to 1."""
    total_demand = demand_df['demand_amount'].fillna(0).sum()
    if flagged_df.empty or total_demand <= 0:
        return 0.0
    return float(flagged_df['leakage_amount'].sum() / total_demand)


def classify_leakage_severity(leakage_amount: float, rules: Dict) -> str:
    """
    Classify leakage into severity bands based on configured thresholds.
    Returns: 'minor', 'medium', or 'major'
    """
    if leakage_amount < rules['minor_leakage_amount']:
        return 'minor'
    elif leakage_amount < rules['major_leakage_amount']:
        return 'medium'
    else:
        return 'major'


def generate_record_action(row: pd.Series, rules: Dict) -> Tuple[str, str]:
    """
    Generate recommended action and priority for a flagged record.
    Returns: (recommended_action, action_priority)
    """
    leakage = row.get('leakage_amount', 0)
    advisor = row.get('advisor_name', '')
    job_card_id = row.get('job_card_id', 'UNKNOWN')
    repair_category = row.get('repair_category', row.get('normalized_repair_key', 'Unknown repair'))
    
    # Check for chronic leakage at category level
    if row.get('is_chronic_category', False):
        rate = row.get('category_delay_rate', 0) * 100
        return (
            f"URGENT: {repair_category} is a chronic leakage category — appears in over {rate:.1f}% of jobs. "
            f"Schedule process review for this repair type this week.",
            "Immediate"
        )
    
    if leakage >= rules['major_leakage_amount']:
        if advisor:
            return (
                f"Contact {advisor} immediately. Review RO {job_card_id} — {repair_category} repair "
                f"was demanded but not billed. Potential revenue recovery: ${leakage:.2f}.",
                "Immediate"
            )
        else:
            return (
                f"Escalate RO {job_card_id} to workshop manager. {repair_category} repair unbilled — "
                f"review job card and recover billing before invoice is closed.",
                "Immediate"
            )
    elif leakage >= rules['minor_leakage_amount']:
        return (
            f"Flag for advisor review in next daily briefing. {repair_category} partially billed "
            f"on RO {job_card_id}. Leakage: ${leakage:.2f}.",
            "This Week"
        )
    else:
        return (
            f"Log for weekly review. Minor billing gap on {repair_category} — "
            f"confirm with advisor if intentional.",
            "Monitor"
        )


def analyze_bill_vs_demand(
    demand_df: pd.DataFrame,
    billing_df: pd.DataFrame,
    source_file_name: str = "uploaded_file.csv",
    source_sheet_name: str = "Sheet1"
) -> pd.DataFrame:
    """
    Main analysis function for Bill vs Demand Gap module.
    
    Args:
        demand_df: DataFrame with demand records (must have repair description/demand columns)
        billing_df: DataFrame with billing records (must have billing item columns)
        source_file_name: Name of source file for traceability
        source_sheet_name: Sheet name for traceability
    
    Returns:
        DataFrame with flagged records, explanations, and recommended actions
    """
    rules = load_rules()
    
    # Standardize column names to expected schema
    # Demand DataFrame columns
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
    
    # Work on copies so the caller's data is never changed
    demand_df = demand_df.copy()
    billing_df = billing_df.copy()

    # Create normalized keys for matching
    demand_df['normalized_repair_key'] = demand_df[demand_col].apply(normalize_repair_key)
    billing_df['normalized_repair_key'] = billing_df[billing_col].apply(normalize_repair_key)
    
    # A combined file has the billed amount on the same row. Otherwise look it up.
    if 'billed_amount' not in demand_df.columns:
        if 'billed_amount' not in billing_df.columns:
            raise ValueError("Missing required column: billed_amount")
        demand_df['billed_amount'] = match_billed_amounts(demand_df, billing_df)
    demand_df['was_billed'] = demand_df['billed_amount'].fillna(0) > 0
    
    # Calculate leakage for unbilled items
    demand_df['leakage_amount'] = demand_df.apply(
        lambda row: calculate_leakage(
            row.get('demand_amount', 0),
            row.get('billed_amount', 0)
        ), axis=1
    )
    
    # Only keep rows where there was actual leakage
    flagged_df = demand_df[demand_df['leakage_amount'] > 0].copy()
    
    if flagged_df.empty:
        return pd.DataFrame()
    
    # Classify severity
    flagged_df['leakage_severity'] = flagged_df['leakage_amount'].apply(
        lambda x: classify_leakage_severity(x, rules)
    )
    
    # Calculate category-level chronic leakage rate
    # Chronic = appears frequently in flagged items (not just 1-2 occurrences)
    category_counts = flagged_df.groupby('normalized_repair_key').size()
    # A category is chronic if it has multiple occurrences OR high rate in flagged items
    chronic_categories = category_counts[category_counts >= 2].index.tolist()
    # Also check rate: if category represents >10% of total demand items
    if len(demand_df) > 0:
        category_rates = category_counts / len(demand_df)
        chronic_from_rate = category_rates[category_rates >= rules['chronic_leakage_rate']].index.tolist()
        chronic_categories = list(set(chronic_categories) | set(chronic_from_rate))
    
    flagged_df['is_chronic_category'] = flagged_df['normalized_repair_key'].isin(chronic_categories)
    flagged_df['category_delay_rate'] = flagged_df['normalized_repair_key'].map(category_rates)
    
    # Generate explanations and actions
    actions = flagged_df.apply(lambda row: generate_record_action(row, rules), axis=1)
    flagged_df['recommended_action'] = [a[0] for a in actions]
    flagged_df['action_priority'] = [a[1] for a in actions]
    
    flagged_df['explanation'] = flagged_df.apply(
        lambda row: f"{row['normalized_repair_key']} was demanded but not fully billed. "
                    f"Leakage amount: ${row['leakage_amount']:.2f}.", axis=1
    )
    
    # Add traceability columns
    flagged_df['source_file_name'] = source_file_name
    flagged_df['source_sheet_name'] = source_sheet_name
    flagged_df['source_row_number'] = flagged_df.index + 1
    
    # Rename normalized_repair_key to repair_category for output clarity
    flagged_df['repair_category'] = flagged_df['normalized_repair_key']
    
    return flagged_df


def generate_pattern_action_plan(flagged_df: pd.DataFrame, rules: Dict) -> Dict:
    """
    Generate pattern-level action plan from analysis results.
    
    Returns:
        Dict with top categories, advisors, chronic categories, and total recoverable revenue
    """
    if flagged_df.empty:
        return {
            'top_leakage_categories': [],
            'top_advisors_leakage': [],
            'chronic_categories': [],
            'total_recoverable_revenue': 0
        }
    
    # Top 3 leakage categories by total leaked value
    category_leakage = flagged_df.groupby('repair_category')['leakage_amount'].sum().sort_values(ascending=False)
    top_categories = [
        {'category': cat, 'total_leakage': float(amt), 'job_count': int((flagged_df['repair_category'] == cat).sum())}
        for cat, amt in category_leakage.head(3).items()
    ]
    
    # Top 3 advisors by leakage frequency (if advisor data exists)
    top_advisors = []
    if 'advisor_name' in flagged_df.columns:
        advisor_leakage = flagged_df.groupby('advisor_name').agg({
            'leakage_amount': 'sum',
            'job_card_id': 'count'
        }).rename(columns={'job_card_id': 'job_count'}).sort_values('leakage_amount', ascending=False)
        
        top_advisors = [
            {'advisor': adv, 'total_leakage': float(row['leakage_amount']), 'job_count': int(row['job_count'])}
            for adv, row in advisor_leakage.head(3).iterrows()
        ]
    
    # Chronic categories (crossing threshold)
    chronic_categories = (
        flagged_df.groupby('repair_category')
        .size()
        .apply(lambda x: x / len(flagged_df) if len(flagged_df) > 0 else 0)
    )
    chronic_list = chronic_categories[chronic_categories >= rules['chronic_leakage_rate']].index.tolist()
    
    return {
        'top_leakage_categories': top_categories,
        'top_advisors_leakage': top_advisors,
        'chronic_categories': chronic_list,
        'total_recoverable_revenue': float(flagged_df['leakage_amount'].sum())
    }


def generate_strategic_next_steps(flagged_df: pd.DataFrame, pattern_summary: Dict, rules: Dict) -> Dict:
    """
    Generate strategic next steps at 7-day, 30-day, and 90-day horizons.
    """
    major_count = len(flagged_df[flagged_df['leakage_severity'] == 'major']) if not flagged_df.empty else 0
    chronic_count = len(pattern_summary.get('chronic_categories', []))
    
    return {
        'seven_days': f"Recover billing on all {major_count} Major leakage ROs still open. "
                      f"Review each with advisor/zone manager to ensure billing capture.",
        'thirty_days': f"Run advisor-level leakage review; add demand capture checkpoint "
                       f"to job card sign-off process. Address {chronic_count} chronic "
                       f"leakage categories identified.",
        'ninety_days': f"Implement systematic demand-to-bill conversion tracking; set monthly "
                       f"leakage target of <10%. Review and optimize repair category workflows."
    }