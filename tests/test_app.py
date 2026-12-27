"""Open the results screen for every module and check that it loads without errors."""

from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).parent.parent

DATA = {
    'bill_vs_demand': pd.read_csv(ROOT / "data/samples/sample_bill_vs_demand.csv"),
    'parts_stock_health': pd.DataFrame({
        'part_description': ['Oil Filter', 'Air Filter'], 'current_stock_qty': [10, 15],
        'avg_monthly_issue': [8, 0.5], 'stock_age_months': [1, 8],
        'stock_value': [150, 80], 'reorder_level': [10, 2]}),
    'accidental_productivity': pd.DataFrame({
        'job_card_id': ['BS-001'], 'service_type': ['Bodyshop Repair'], 'bay_id': ['BAY-1'],
        'parts_wait_hours': [4.5], 'approval_wait_hours': [0], 'estimated_hours': [8],
        'actual_hours': [12], 'vehicles_per_bay_this_month': [8]}),
    'tat_service_mix': pd.DataFrame({
        'job_card_id': ['RO-001'], 'service_type': ['Oil Change'], 'promised_hours': [1],
        'actual_hours': [3], 'advisor_name': ['John Smith'], 'customer_id': ['CUST-1'],
        'is_repeat_visit': [True]}),
    'voc_csi_projection': pd.DataFrame({
        'customer_id': ['CUST-1'], 'previous_csi_score': [6], 'gap_months_since_last_visit': [11],
        'has_complaint': [True], 'upsell_declined': [True], 'job_card_id': ['RO-001']}),
}


def open_results(module):
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
    app.session_state['current_df'] = DATA[module].copy()
    app.session_state['current_module'] = module
    app.session_state['source_file'] = 'sample.csv'
    app.session_state['analysis_done'] = True
    return app.run()


@pytest.mark.parametrize('module', DATA)
def test_results_screen_loads(module):
    app = open_results(module)
    assert not app.exception
    assert len(app.metric) == 4


def test_leakage_rate_card():
    metrics = {m.label: m.value for m in open_results('bill_vs_demand').metric}
    assert metrics['Leakage Rate'] == '76.9%'
