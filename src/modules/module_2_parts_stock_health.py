# Module 2: Parts Stock Health Analyzer
# Identifies dead stock, slow-moving, and under-ordered parts

import pandas as pd
from typing import Tuple, Dict, List, Optional
import yaml
from pathlib import Path
from datetime import datetime


def load_rules() -> Dict:
    """Load business rules from config/rules.yaml"""
    rules_path = Path(__file__).parent.parent.parent / "config" / "rules.yaml"
    with open(rules_path, 'r') as f:
        return yaml.safe_load(f)['parts_stock']


def classify_stock_health(row: pd.Series, rules: Dict, category_avg: Dict = None) -> Tuple[str, str]:
    """
    Classify parts into stock health categories.
    
    Returns: (classification, recommended_action)
    """
    part_description = row.get('part_description', row.get('part_name', 'Unknown'))
    avg_monthly_issue = row.get('avg_monthly_issue', 0)
    stock_age_months = row.get('stock_age_months', 0)
    current_stock = row.get('current_stock_qty', row.get('current_stock', 0))
    reorder_level = row.get('reorder_level', 0)
    lead_time_days = row.get('lead_time_days', 3)
    stock_value = row.get('stock_value', 0)
    
    # Dead stock: no movement for 6+ months
    if stock_age_months >= rules['dead_stock_months']:
        return (
            'dead_stock',
            f"Write-off review required. {part_description} has had no movement for {stock_age_months} months. "
            f"Raise with parts manager: return to supplier, offer discount, or write off. Locked value: ${stock_value:.2f}."
        )
    
    # Slow-moving: below threshold for monthly issue rate
    if avg_monthly_issue <= rules['slow_moving_max_avg_issue_per_month']:
        return (
            'slow_moving',
            f"Review order frequency. {part_description} moving at {avg_monthly_issue:.1f} units/month. "
            f"Consider reducing reorder quantity or replacing with on-demand ordering."
        )
    
    # Fast-moving parts
    if avg_monthly_issue >= rules['fast_moving_min_avg_issue_per_month']:
        # Check if stock is low
        if current_stock <= reorder_level:
            return (
                'fast_moving_low_stock',
                f"Reorder now. {part_description} is fast-moving but stock is below safe level. "
                f"Place order today to avoid stockout."
            )
        else:
            return (
                'fast_moving_adequate',
                f"No action needed. Monitor to ensure reorder level ({reorder_level}) is maintained."
            )
    
    # Under-ordered: demand exceeds stock
    demand_count = row.get('demand_count', 0)
    if demand_count > current_stock:
        return (
            'under_ordered',
            f"Increase stock immediately. {part_description} demand is {demand_count} but current stock is {current_stock}. "
            f"Risk of job delay and revenue loss if not restocked within {lead_time_days} days."
        )
    
    # Default: adequate stock
    return (
        'adequate',
        f"No action needed. Monitor stock levels for {part_description}."
    )


def calculate_action_priority(classification: str) -> str:
    """Map classification to action priority."""
    priority_map = {
        'dead_stock': 'This Week',
        'under_ordered': 'Immediate',
        'slow_moving': 'This Month',
        'fast_moving_low_stock': 'Immediate',
        'fast_moving_adequate': 'Monitor',
        'adequate': 'Monitor'
    }
    return priority_map.get(classification, 'Monitor')


def generate_explanation(classification: str, part_description: str, row: pd.Series) -> str:
    """Generate plain English explanation for the classification."""
    explanations = {
        'dead_stock': f"{part_description} has had no movement for {row.get('stock_age_months', 0)} months, indicating dead stock.",
        'slow_moving': f"{part_description} moves at only {row.get('avg_monthly_issue', 0):.1f} units per month, below the slow-moving threshold.",
        'under_ordered': f"{part_description} demand ({row.get('demand_count', 0)}) exceeds current stock ({row.get('current_stock_qty', 0)}).",
        'fast_moving_low_stock': f"{part_description} is fast-moving but at risk of stockout.",
        'fast_moving_adequate': f"{part_description} has adequate stock for its movement rate.",
        'adequate': f"{part_description} stock levels are within acceptable range."
    }
    return explanations.get(classification, f"{part_description} stock status assessed.")


def analyze_parts_stock(
    parts_df: pd.DataFrame,
    source_file_name: str = "uploaded_file.csv",
    source_sheet_name: str = "Sheet1"
) -> pd.DataFrame:
    """
    Main analysis function for Parts Stock Health module.
    
    Args:
        parts_df: DataFrame with parts inventory data
        source_file_name: Name of source file for traceability
        source_sheet_name: Sheet name for traceability
    
    Returns:
        DataFrame with classified parts, explanations, and recommended actions
    """
    rules = load_rules()
    
    # Required columns - try to find alternatives
    part_col = None
    for col in ['part_description', 'part_name', 'part_number_description', 'parts_description']:
        if col in parts_df.columns:
            part_col = col
            break
    
    stock_col = None
    for col in ['current_stock_qty', 'current_stock', 'stock_quantity', 'quantity_on_hand']:
        if col in parts_df.columns:
            stock_col = col
            break
    
    if part_col is None:
        raise ValueError("Missing required column: part_description or part_name")
    
    # Calculate average monthly issue if not present but demand data exists
    if 'avg_monthly_issue' not in parts_df.columns and 'total_issued_last_6_months' in parts_df.columns:
        parts_df['avg_monthly_issue'] = parts_df['total_issued_last_6_months'] / 6
    
    # Calculate stock age if not present
    if 'stock_age_months' not in parts_df.columns and 'days_since_last_movement' in parts_df.columns:
        parts_df['stock_age_months'] = parts_df['days_since_last_movement'] / 30
    
    # Ensure required columns exist with defaults
    if 'avg_monthly_issue' not in parts_df.columns:
        parts_df['avg_monthly_issue'] = 0
    if 'stock_age_months' not in parts_df.columns:
        parts_df['stock_age_months'] = 0
    if 'current_stock_qty' not in parts_df.columns and stock_col:
        parts_df['current_stock_qty'] = parts_df[stock_col]
    
    # Classify each part
    classifications = []
    for idx, row in parts_df.iterrows():
        classification, action = classify_stock_health(row, rules)
        classifications.append({
            'classification': classification,
            'recommended_action': action,
            'action_priority': calculate_action_priority(classification),
            'explanation': generate_explanation(classification, row.get(part_col, 'Unknown'), row)
        })
    
    # Add results to dataframe
    result_df = parts_df.copy()
    for col in ['classification', 'recommended_action', 'action_priority', 'explanation']:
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
        Dict with dead stock value, under-ordered parts, and review priorities
    """
    if flagged_df.empty:
        return {
            'dead_stock_value': 0,
            'under_ordered_parts': [],
            'stockout_risk_parts': [],
            'top_dead_stock_parts': []
        }
    
    # Dead stock summary
    dead_stock = flagged_df[flagged_df['classification'] == 'dead_stock']
    dead_stock_value = float(dead_stock['stock_value'].sum()) if 'stock_value' in dead_stock.columns else 0
    
    # Top 5 dead stock by value
    top_dead = dead_stock.nlargest(5, 'stock_value') if 'stock_value' in dead_stock.columns else dead_stock.head(5)
    top_dead_stock = [
        {'part': row.get('part_description', row.get('part_name', 'Unknown')), 
         'value': float(row.get('stock_value', 0)),
         'age_months': int(row.get('stock_age_months', 0))}
        for _, row in top_dead.iterrows()
    ]
    
    # Under-ordered parts (stockout risk)
    under_ordered = flagged_df[flagged_df['classification'] == 'under_ordered']
    under_ordered_parts = [
        {'part': row.get('part_description', row.get('part_name', 'Unknown')),
         'demand': int(row.get('demand_count', 0)),
         'stock': int(row.get('current_stock_qty', 0))}
        for _, row in under_ordered.iterrows()
    ]
    
    # Fast-moving low stock (immediate reorder needed)
    low_stock = flagged_df[flagged_df['classification'] == 'fast_moving_low_stock']
    stockout_risk = [
        {'part': row.get('part_description', row.get('part_name', 'Unknown')),
         'stock': int(row.get('current_stock_qty', 0)),
         'reorder_level': int(row.get('reorder_level', 0))}
        for _, row in low_stock.iterrows()
    ]
    
    return {
        'dead_stock_value': dead_stock_value,
        'under_ordered_parts': under_ordered_parts,
        'stockout_risk_parts': stockout_risk,
        'top_dead_stock_parts': top_dead_stock,
        'total_dead_stock_count': len(dead_stock),
        'total_under_ordered_count': len(under_ordered)
    }


def generate_strategic_next_steps(flagged_df: pd.DataFrame, pattern_summary: Dict, rules: Dict) -> Dict:
    """
    Generate strategic next steps at 7-day, 30-day, and 90-day horizons.
    """
    return {
        'seven_days': f"Place orders for all {pattern_summary.get('total_under_ordered_count', 0)} under-ordered high-demand parts; "
                      f"initiate write-off review for ${pattern_summary.get('dead_stock_value', 0):.0f} in dead stock.",
        'thirty_days': "Adjust reorder levels for all fast-moving parts; remove slow-moving items from automatic reorder lists.",
        'ninety_days': "Implement movement-based ordering policy; set dead stock tolerance threshold to minimize locked capital."
    }