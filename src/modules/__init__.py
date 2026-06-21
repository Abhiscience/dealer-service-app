"""
Dealer Aftersales Intelligence Copilot - Modules Package
"""
from .module_1_bill_vs_demand import analyze_bill_vs_demand
from .module_2_parts_stock_health import analyze_parts_stock
from .module_3_accidental_productivity import analyze_accidental_productivity
from .module_4_tat_service_mix import analyze_tat_and_service_mix
from .module_5_voc_csi_projection import analyze_voc_csi_projection

__all__ = [
    'analyze_bill_vs_demand',
    'analyze_parts_stock',
    'analyze_accidental_productivity',
    'analyze_tat_and_service_mix',
    'analyze_voc_csi_projection'
]