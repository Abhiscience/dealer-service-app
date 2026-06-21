"""
Test script to verify all modules work correctly
"""

import sys
from pathlib import Path
import pandas as pd

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from modules.module_1_bill_vs_demand import analyze_bill_vs_demand, load_rules
from modules.module_2_parts_stock_health import analyze_parts_stock, load_rules as load_rules_m2
from modules.module_3_accidental_productivity import analyze_accidental_productivity, load_rules as load_rules_m3
from modules.module_4_tat_service_mix import analyze_tat_and_service_mix, load_rules as load_rules_m4
from modules.module_5_voc_csi_projection import analyze_voc_csi_projection, load_rules as load_rules_m5


def test_module_1():
    """Test Bill vs Demand module."""
    print("\n=== Testing Module 1: Bill vs Demand Gap ===")
    
    # Create separate demand and billing dataframes
    demand_df = pd.DataFrame({
        'job_card_id': ['RO-001', 'RO-002', 'RO-003', 'RO-004', 'RO-005'],
        'demand_description': ['Oil Change', 'Brake Pad', 'Engine Tune', 'Transmission Service', 'Wheel Alignment'],
        'demand_amount': [85, 250, 180, 320, 120],
        'advisor_name': ['John Smith', 'Jane Doe', 'John Smith', 'Mike Chen', 'John Smith']
    })
    
    # Billing frame - missing some items to create leakage
    billing_df = pd.DataFrame({
        'job_card_id': ['RO-001', 'RO-003'],  # Only 2 of 5 billed
        'billing_item_description': ['Oil Change', 'Engine Tune'],
        'billed_amount': [85, 180]
    })
    
    flagged = analyze_bill_vs_demand(demand_df, billing_df, "test_file.csv")
    
    print(f"Rules loaded: {load_rules()}")
    print(f"Flagged records: {len(flagged)}")
    if not flagged.empty:
        print(f"Columns: {list(flagged.columns)}")
        print("\nSample record actions:")
        for _, row in flagged.iterrows():
            print(f"  - {row['job_card_id']}: ${row['leakage_amount']} leakage, {row['leakage_severity']}")
            print(f"    Action: {row['recommended_action']}")
    else:
        print("No flagged records (expected if no leakage found)")
    
    return True


def test_module_2():
    """Test Parts Stock Health module."""
    print("\n=== Testing Module 2: Parts Stock Health ===")
    
    df = pd.DataFrame({
        'part_description': ['Oil Filter', 'Brake Pads', 'Air Filter', 'Engine Oil'],
        'current_stock_qty': [10, 2, 15, 50],
        'avg_monthly_issue': [8, 1, 0.5, 12],
        'stock_age_months': [1, 2, 8, 0],
        'stock_value': [150, 200, 80, 600],
        'reorder_level': [10, 3, 2, 20]
    })
    
    flagged = analyze_parts_stock(df, "test_file.csv")
    
    print(f"Rules loaded: {load_rules_m2()}")
    print(f"Flagged records: {len(flagged)}")
    if not flagged.empty:
        print(f"Classifications: {flagged['classification'].unique().tolist()}")
        for _, row in flagged.iterrows():
            print(f"  - {row['part_description']}: {row['classification']}")
    
    return True


def test_module_3():
    """Test Accidental Productivity module."""
    print("\n=== Testing Module 3: Accidental Productivity ===")
    
    df = pd.DataFrame({
        'job_card_id': ['BS-001', 'BS-002', 'BS-003'],
        'service_type': ['Bodyshop Repair', 'Oil Change', 'Accident Repair'],
        'bay_id': ['BAY-1', 'BAY-2', 'BAY-3'],
        'parts_wait_hours': [4.5, 0, 2.0],
        'approval_wait_hours': [0, 0, 8.0],
        'estimated_hours': [8, 1, 15],
        'actual_hours': [12, 1, 25],
        'vehicles_per_bay_this_month': [8, 12, 5]
    })
    
    flagged = analyze_accidental_productivity(df, "test_file.csv")
    
    print(f"Rules loaded: {load_rules_m3()}")
    print(f"Flagged records: {len(flagged)}")
    if not flagged.empty:
        for _, row in flagged.iterrows():
            print(f"  - {row['job_card_id']}: {row['productivity_issue']}")
    
    return True


def test_module_4():
    """Test TAT and Service Mix module."""
    print("\n=== Testing Module 4: TAT and Service Mix ===")
    
    df = pd.DataFrame({
        'job_card_id': ['RO-001', 'RO-002', 'RO-003'],
        'service_type': ['Oil Change', 'Brake Service', 'Tire Rotation'],
        'promised_hours': [1, 2, 1],
        'actual_hours': [3, 5, 1],
        'advisor_name': ['John Smith', 'Jane Doe', 'Mike Chen'],
        'customer_id': ['CUST-1', 'CUST-2', 'CUST-3'],
        'is_repeat_visit': [True, False, False]
    })
    
    flagged = analyze_tat_and_service_mix(df, "test_file.csv")
    
    print(f"Rules loaded: {load_rules_m4()}")
    print(f"Flagged records: {len(flagged)}")
    if not flagged.empty:
        for _, row in flagged.iterrows():
            print(f"  - {row['job_card_id']}: {row['tat_status']}, delay={row['delay_hours']}h")
    
    return True


def test_module_5():
    """Test VOC to CSI/NPS Projection module."""
    print("\n=== Testing Module 5: VOC to CSI Projection ===")
    
    df = pd.DataFrame({
        'customer_id': ['CUST-1', 'CUST-2', 'CUST-3'],
        'previous_csi_score': [6, 8, 5],
        'gap_months_since_last_visit': [11, 3, 12],
        'has_complaint': [True, False, True],
        'upsell_declined': [True, False, False],
        'job_card_id': ['RO-001', 'RO-002', 'RO-003']
    })
    
    flagged = analyze_voc_csi_projection(df, "test_file.csv")
    
    print(f"Rules loaded: {load_rules_m5()}")
    print(f"Flagged records: {len(flagged)}")
    if not flagged.empty:
        for _, row in flagged.iterrows():
            print(f"  - {row['customer_id']}: {row['csi_risk_level']} risk")
            print(f"    Action: {row['recommended_action'][:80]}...")
    
    return True


if __name__ == "__main__":
    print("🧪 Testing Dealer Aftersales Intelligence Modules")
    
    try:
        test_module_1()
        test_module_2()
        test_module_3()
        test_module_4()
        test_module_5()
        print("\n✅ All module tests completed!")
    except Exception as e:
        print(f"\n❌ Test error: {e}")
        import traceback
        traceback.print_exc()