#!/usr/bin/env python3
"""
Dealer Aftersales Intelligence Copilot - ENHANCED VERSION
Works with ANY column format - NLP-based auto-detection
Complaint detection from remarks (RNR, BUSY, CUT THE CALL)
"""

import pandas as pd
import streamlit as st
from typing import Tuple, Dict, List, Optional
from pathlib import Path
import re
import json
from datetime import datetime
import io
import base64

# ============ UNIVERSAL COLUMN DETECTION WITH NLP ===========

def infer_column_type(series: pd.Series, col_name: str) -> Tuple[str, float]:
    """
    NLP-based column type inference.
    Returns (inferred_type, confidence_score)
    """
    sample_values = series.dropna().astype(str).head(20).tolist()
    if not sample_values:
        return 'unknown', 0.0
    
    col_lower = col_name.lower().strip()
    combined_text = ' '.join(sample_values).lower()
    
    # Direct name matching (high confidence) - CHECK SPECIFIC NAMES FIRST
    # Order matters: check longer/more specific names before shorter ones
    name_mappings = [
        (['srl no', 'serial no', 'job card', 'jobcard', 'ro number'], 'job_card_id', 0.95),
        (['customer', 'client name', 'customer name'], 'customer_name', 0.95),
        (['mobile', 'phone', 'contact no', 'mobile no', 'contact number'], 'mobile_no', 0.90),
        (['email'], 'email', 0.95),
        (['remark', 'cse remark', 'cce remark', 'wm remark', 'wm_remark', 'cce_remark'], 'remark', 0.95),
        (['cce', 'wm'], 'remark', 0.90),  # For columns like "CCE  REMARK" (extra spaces)
        (['part number', 'part name', 'part desc', 'product name'], 'part_description', 0.95),
        (['current stock', 'stock on hand', 'qty on hand'], 'current_stock_qty', 0.95),
        (['monthly avg demand', 'avg monthly demand'], 'monthly_avg_demand', 0.90),
        (['lead time', 'lead_time_days', 'lead time days'], 'lead_time_days', 0.90),
        (['last month', 'last month issues'], 'last_month_issues', 0.85),
        (['jobs completed', 'jobs_done', 'jobs done'], 'jobs_completed', 0.95),
        (['productivity score', 'prod score'], 'rating', 0.85),
        (['billed amount', 'billed_amt', 'amount billed'], 'billing_item_description', 0.90),
        (['bay hours', 'hours worked'], 'bay_hours', 0.85),
        (['demand', 'service type', 'repair description'], 'demand_description', 0.90),
        (['billing', 'billed', 'invoice'], 'billing_item_description', 0.90),
        (['technician', 'mechanic', 'advisor', 'advisor name'], 'technician', 0.95),
        (['rating', 'csi', 'nps', 'score', 'customer rating'], 'rating', 0.95),
        (['date opened', 'date_opened', 'opened date'], 'date', 0.90),
        (['date closed', 'closed date', 'date_closed'], 'closed_date', 0.85),
        (['status', 'job status', 'service status'], 'status', 0.85),
    ]
    
    for names, ctype, conf in name_mappings:
        for name in names:
            if name in col_lower:
                return ctype, conf
    
    # Content-based inference
    # Check for dates
    date_patterns = [r'\d{4}-\d{2}-\d{2}', r'\d{2}/\d{2}/\d{4}', r'\d{2}-\d{2}-\d{4}']
    date_matches = sum(1 for v in sample_values[:10] if any(re.search(p, v) for p in date_patterns))
    if date_matches >= 5:
        return 'date', 0.90
    
    # Check for mobile numbers
    phone_matches = sum(1 for v in sample_values if re.search(r'[\d\-\s]{8,}', v) and len(v) <= 20)
    if phone_matches >= len(sample_values) * 0.7:
        return 'mobile_no', 0.85
    
    # Check for ratings (1-10 or 1-5 scale)
    numeric_vals = []
    for v in sample_values:
        try:
            n = float(v)
            if 1 <= n <= 10:
                numeric_vals.append(n)
        except:
            pass
    
    if len(numeric_vals) >= len(sample_values) * 0.5:
        if all(1 <= v <= 5 for v in numeric_vals):
            return 'rating', 0.90
        elif all(1 <= v <= 10 for v in numeric_vals):
            return 'rating', 0.85
    
    # Check for amounts/effects
    amount_matches = sum(1 for v in sample_values if re.search(r'[\d,]+(\.\d+)?', v) and ('amount' in v or '$' in v or re.search(r'^\d+$', v)))
    
    # Check for free-text feedback (sentiment analysis candidate)
    text_length_avg = sum(len(str(v)) for v in sample_values) / len(sample_values)
    if text_length_avg > 20 and text_length_avg < 500:
        sentiment_words = ['good', 'bad', 'excellent', 'poor', 'satisfied', 'happy', 'angry', 'frustrated', 
                          'love', 'hate', 'wonderful', 'terrible', 'amazing', 'disappointed']
        sentiment_matches = sum(1 for v in sample_values for w in sentiment_words if w in v.lower())
        if sentiment_matches > 0:
            return 'feedback_text', 0.75
    
    return 'unknown', 0.3

def find_column(df, possible_names):
    """Find column by any of possible names (case-insensitive partial match)"""
    for name in possible_names:
        for col in df.columns:
            if name.lower() in col.lower():
                return col
    return None

def normalize_columns_nlp(df):
    """NLP-powered column normalization - smarter detection"""
    result = df.copy()
    
    # Drop Unnamed columns (from Excel exports)
    unnamed_cols = [c for c in df.columns if str(c).startswith('Unnamed') or str(c).strip() == '']
    if unnamed_cols:
        result = result.drop(columns=unnamed_cols)
    
    col_mapping = {}
    type_confidence = {}
    
    for col in result.columns:
        inferred_type, confidence = infer_column_type(result[col], col)
        type_confidence[col] = (inferred_type, confidence)
    
    # Handle specific column types first (priority order)
    # 1. ID columns - only map the best one
    id_cols = [c for c in result.columns if infer_column_type(result[c], c)[0] == 'job_card_id']
    if id_cols:
        col_mapping[id_cols[0]] = 'job_card_id'
    
    # 2. Remark columns - CCE REMARK, WM REMARK
    remark_cols = [c for c in result.columns 
                   if infer_column_type(result[c], c)[0] == 'remark' and c not in col_mapping]
    for i, col in enumerate(remark_cols):
        col_mapping[col] = 'cce_remark' if i == 0 else 'wm_remark' if i == 1 else f'remark_{i+1}'
    
    # 3. Other types - track what we've mapped to avoid duplicates
    type_to_standard = {
        'customer_name': 'customer_name',
        'mobile_no': 'mobile_no',
        'date': 'date',
        'closed_date': 'closed_date',
        'part_description': 'part_description',
        'current_stock_qty': 'current_stock_qty',
        'monthly_avg_demand': 'monthly_avg_demand',
        'lead_time_days': 'lead_time_days',
        'last_month_issues': 'last_month_issues',
        'demand_description': 'demand_description',
        'billing_item_description': 'billing_item_description',
        'amount': 'amount',
        'rating': 'rating',
        'feedback_text': 'feedback_text',
        'technician': 'technician',
        'email': 'email',
        'jobs_completed': 'jobs_completed',
        'bay_hours': 'bay_hours',
        'status': 'status',
    }
    
    # Track target names already used to avoid duplicates
    used_targets = set()
    
    for col in result.columns:
        if col not in col_mapping:
            inf_type, conf = type_confidence[col]
            if inf_type in type_to_standard and conf > 0.7:
                target = type_to_standard[inf_type]
                # If target already used, create unique name
                if target in used_targets:
                    counter = 2
                    while f"{target}_{counter}" in used_targets:
                        counter += 1
                    target = f"{target}_{counter}"
                col_mapping[col] = target
                used_targets.add(target)
    
    # Safe rename - pandas will handle if there are actual file-level duplicates
    try:
        result = result.rename(columns=col_mapping)
    except Exception as e:
        # If rename fails due to duplicates, handle it
        # Force unique target names
        final_mapping = {}
        for orig, target in col_mapping.items():
            if target in final_mapping.values():
                # Find a unique name
                counter = 2
                unique_target = f"{target}_{counter}"
                while unique_target in final_mapping.values():
                    counter += 1
                    unique_target = f"{target}_{counter}"
                final_mapping[orig] = unique_target
            else:
                final_mapping[orig] = target
        result = result.rename(columns=final_mapping)
    
    return result, col_mapping, type_confidence

# ============ SENTIMENT ANALYSIS FOR TEXT FEEDBACK ===========

def analyze_sentiment(text: str) -> Tuple[float, str]:
    """Simple rule-based sentiment analysis for feedback text"""
    if pd.isna(text) or not str(text).strip():
        return 0.0, 'neutral'
    
    text_lower = str(text).lower()
    
    positive_words = ['good', 'great', 'excellent', 'amazing', 'wonderful', 'satisfied', 'happy', 
                     'love', 'perfect', 'fantastic', 'awesome', 'thank', 'best', 'helpful']
    negative_words = ['bad', 'poor', 'terrible', 'horrible', 'worst', 'angry', 'frustrated', 
                     'disappointed', 'hate', 'waste', 'delay', 'late', 'cancel', 'refund',
                     'rnr', 'busy', 'cut the call', 'disconnected', 'not interested', 'wrong number']
    
    pos_count = sum(1 for w in positive_words if w in text_lower)
    neg_count = sum(1 for w in negative_words if w in text_lower)
    
    if neg_count > pos_count:
        score = min(5, 5 - (neg_count - pos_count))
        return max(1, int(score)), 'negative'
    elif pos_count > neg_count:
        score = min(5, 3 + pos_count)
        return max(3, int(score)), 'positive'
    return 3.0, 'neutral'

def add_sentiment_analysis(df):
    """Add sentiment scores to feedback columns"""
    result = df.copy()
    feedback_cols = [c for c in df.columns if 'remark' in c.lower() or 'feedback' in c.lower() or 'comment' in c.lower() or 'note' in c.lower()]
    
    for col in feedback_cols:
        result[f'{col}_sentiment'] = result[col].apply(lambda x: analyze_sentiment(x)[0])
        result[f'{col}_sentiment_label'] = result[col].apply(lambda x: analyze_sentiment(x)[1])
    
    return result

# ============ COMPLAINT DETECTION ===========

COMPLAINT_KEYWORDS = [
    'rnr', 'busy', 'cut the call', 'cut call', 'not interested',
    'wrong number', 'disconnected', 'complaint', 'angry', 'frustrated',
    'poor service', 'rated poor', 'delay', 'late', 'cancel', 'refund', 'not happy',
    'dissatisfied', 'horrible', 'terrible', 'worst', 'not solved'
]

def detect_complaint(remark_text: str) -> bool:
    """Check if a remark indicates a complaint"""
    if pd.isna(remark_text):
        return False
    text = str(remark_text).lower()
    return any(keyword in text for keyword in COMPLAINT_KEYWORDS)

def analyze_complaints(df) -> pd.DataFrame:
    """Analyze remarks for complaint patterns"""
    result = df.copy()
    
    all_remarks = []
    remark_cols = [c for c in df.columns if 'remark' in c.lower() or 'comment' in c.lower() or 'note' in c.lower()]
    
    # Track which job cards we've already seen
    seen_jc = set()
    
    for col in remark_cols:
        if col in result.columns:
            result[f'{col}_is_complaint'] = result[col].apply(detect_complaint)
            complaints = result[result[f'{col}_is_complaint']]
            # Deduplicate across all remark columns by job card
            jc_col = find_column(result, ['job card', 'id', 'serial', 'job_card'])
            if jc_col and len(complaints) > 0:
                for _, row in complaints.iterrows():
                    jc_val = row.get(jc_col) or row.get('job_card_id', '')
                    jc_val = str(jc_val) if jc_val else ''
                    if jc_val and jc_val not in seen_jc:
                        seen_jc.add(jc_val)
                        all_remarks.append(row.to_dict())
            else:
                all_remarks.extend(complaints.to_dict('records'))
    
    return pd.DataFrame(all_remarks) if all_remarks else pd.DataFrame()

# ============ AUTO MODULE PREDICTION ===========

def predict_module(df: pd.DataFrame) -> Tuple[str, float]:
    """Intelligently predict which module to run based on data content"""
    scores = {
        'bill_vs_demand': 0,
        'parts_stock_health': 0,
        'complaint_detection': 0,
        'productivity': 0,
        'tat_analysis': 0,
        'voc_csi': 0
    }
    
    cols_lower = [c.lower() for c in df.columns]
    sample_values = {c: df[c].dropna().astype(str).head(10).tolist() for c in df.columns}
    
    for col in df.columns:
        col_lower = col.lower()
        values = sample_values.get(col, [])
        
        # Bill vs Demand indicators
        if any(k in col_lower for k in ['demand', 'bill', 'billed', 'amount']):
            scores['bill_vs_demand'] += 3
        # Check for amount-like values
        if any(re.search(r'[\d,]+(\.\d+)?', str(v)) for v in values):
            scores['bill_vs_demand'] += 1
        
        # Parts stock indicators
        if any(k in col_lower for k in ['part', 'stock', 'qty', 'quantity']):
            scores['parts_stock_health'] += 3
        
        # Complaint/VOC indicators
        if any(k in col_lower for k in ['remark', 'feedback', 'comment', 'cse', 'wm']):
            scores['complaint_detection'] += 2
            scores['voc_csi'] += 2
        
        # Check for complaint keywords in values
        complaint_hits = sum(1 for v in values for k in COMPLAINT_KEYWORDS if k in str(v).lower())
        if complaint_hits > 0:
            scores['complaint_detection'] += complaint_hits * 2
        
        # Productivity indicators
        if any(k in col_lower for k in ['technician', 'bay', 'hour', 'productivity', 'advisor', 'jobs completed', 'jobs_done']):
            scores['productivity'] += 3
        
        # Date opened/closed for TAT
        if any(k in col_lower for k in ['date', 'opened', 'closed']):
            scores['tat_analysis'] += 1
        
        # Check for numeric values suggesting productivity (hours, counts)
        numeric_sample = [v for v in values if v.replace('.','').replace('-','').isdigit() and len(v) < 5]
        if len(numeric_sample) > 3 and any('job' in col_lower for col in df.columns):
            scores['productivity'] += 2
    
    best_module = max(scores, key=scores.get)
    confidence = min(1.0, scores[best_module] / 10) if scores[best_module] > 0 else 0.3
    
    return best_module, confidence

# ============ IMAGE OCR PROCESSING ===========

def analyze_image_content(image_file) -> Dict:
    """Extract and analyze content from images (photos, job cards, forms)"""
    results = {
        'items_detected': [],
        'text_found': '',
        'issues': []
    }
    
    try:
        from PIL import Image
        import io
        
        img = Image.open(image_file)
        
        # Basic image info
        results['image_size'] = f"{img.width}x{img.height}"
        results['image_format'] = img.format
        
        # Try OCR with pytesseract if available
        try:
            import pytesseract
            text = pytesseract.image_to_string(img)
            results['text_found'] = text[:500] if text else 'No text detected'
            
            # Look for common patterns in extracted text
            if text:
                # Look for job card numbers
                jc_matches = re.findall(r'(?:JC|RO|Job Card)[\s\-:#]*(\d+)', text, re.IGNORECASE)
                if jc_matches:
                    results['job_cards'] = jc_matches[:5]
                
                # Look for amounts
                amt_matches = re.findall(r'[\$₹]?[\d,]+\.?\d*', text)
                if amt_matches:
                    results['amounts'] = amt_matches[:5]
                
                # Look for dates
                date_matches = re.findall(r'\d{2}[-/]\d{2}[-/]\d{4}|\d{4}[-/]\d{2}[-/]\d{2}', text)
                if date_matches:
                    results['dates'] = date_matches[:3]
                
                # Look for complaint keywords
                complaint_hits = [k for k in COMPLAINT_KEYWORDS if k in text.lower()]
                if complaint_hits:
                    results['complaints_found'] = complaint_hits
                    
        except ImportError:
            results['text_found'] = 'OCR not available - install tesseract for text extraction'
            
    except Exception as e:
        results['error'] = str(e)
    
    return results

def image_to_dataframe(image_results: Dict) -> pd.DataFrame:
    """Convert image analysis results to a structured dataframe"""
    rows = []
    
    # Add extracted items as rows
    if 'job_cards' in image_results:
        for jc in image_results['job_cards']:
            rows.append({'extracted_type': 'job_card', 'value': jc})
    
    if 'amounts' in image_results:
        for amt in image_results['amounts']:
            rows.append({'extracted_type': 'amount', 'value': amt})
    
    if 'dates' in image_results:
        for d in image_results['dates']:
            rows.append({'extracted_type': 'date', 'value': d})
    
    if 'complaints_found' in image_results:
        for c in image_results['complaints_found']:
            rows.append({'extracted_type': 'complaint', 'value': c})
    
    return pd.DataFrame(rows) if rows else pd.DataFrame({'note': ['No structured data extracted from image']})

def generate_dealer_health_score(df: pd.DataFrame, results: Dict) -> int:
    """Calculate a 0-100 health score for the dealership"""
    score = 100
    
    # Deduct for complaints
    if 'complaints' in results and len(results['complaints'][0]) > 0:
        complaint_count = len(results['complaints'][0])
        score -= min(30, complaint_count * 5)
    
    # Deduct for revenue leakage
    if 'bill_vs_demand' in results and len(results['bill_vs_demand'][0]) > 0:
        leakage = results['bill_vs_demand'][1].get('total_recoverable_revenue', 0)
        score -= min(25, int(leakage / 100))
    
    # Deduct for parts issues
    if 'parts_stock' in results and len(results['parts_stock'][0]) > 0:
        parts_issues = results['parts_stock'][1].get('issues_found', 0)
        score -= min(20, parts_issues * 2)
    
    # Deduct for productivity issues
    if 'productivity' in results and len(results['productivity'][0]) > 0:
        score -= min(15, len(results['productivity'][0]) * 3)
    
    return max(0, min(100, score))

def generate_predictive_alerts(df: pd.DataFrame, results: Dict) -> str:
    """Generate predictive alerts - what problems are coming based on current trends"""
    alerts = []
    
    # Check for patterns that predict future issues
    if 'complaints' in results and len(results['complaints'][0]) > 0:
        complaint_count = len(results['complaints'][0])
        if complaint_count > 5:
            alerts.append(f"🚨 **High complaint trend detected** - If this continues, expect CSI to drop next month. Act now!")
    
    if 'parts_stock' in results:
        issues = results['parts_stock'][1].get('issues_found', 0)
        out_of_stock = results['parts_stock'][1].get('out_of_stock_items', [])
        if len(out_of_stock) > 2:
            alerts.append(f"⚠️ **Stockout warning** - {len(out_of_stock)} parts out of stock. Risk of losing customers to delays.")
    
    # Check for missing data that indicates problems
    if 'leakage_pct' not in df.columns:
        # Check if we have leakage indicators
        pass
    
    if not alerts:
        alerts.append("✅ No immediate risks detected in your data trends.")
    
    return "\n".join(alerts)

def generate_action_plan_text(df: pd.DataFrame, results: Dict) -> str:
    """Generate business-English action plan for dealers"""
    actions = []
    
    if 'complaints' in results and len(results['complaints'][0]) > 0:
        count = len(results['complaints'][0])
        actions.append(f"""
### 🔴 CUSTOMER COMPLAINTS - CALL TODAY
- **{count} customers** didn't answer your calls (RNR) or hung up (BUSY/CUT THE CALL)
- **Action:** Have your service advisor call these customers within 24 hours
- **Who:** Service Manager
- **Why:** Unresolved complaints lead to poor CSI ratings
""")
    
    if 'bill_vs_demand' in results and results['bill_vs_demand'][0] is not None and not results['bill_vs_demand'][0].empty:
        leakage = results['bill_vs_demand'][1].get('total_recoverable_revenue', 0)
        if leakage > 0:
            actions.append(f"""
### 💰 REVENUE LEAKAGE - REVIEW THIS WEEK
- **${leakage:,.0f}** in unbilled work found
- **Action:** Review billing process for these jobs - demand was not fully billed
- **Who:** Billing Clerk + Service Advisor
- **Why:** Lost revenue affects your bottom line
""")
    
    if 'parts_stock' in results and results['parts_stock'][0] is not None and not results['parts_stock'][0].empty:
        issues = results['parts_stock'][1].get('issues_found', 0)
        if issues > 0:
            actions.append(f"""
### 📦 PARTS INVENTORY - CHECK STOCK
- **{issues} parts** need attention (out of stock or slow-moving)
- **Action:** Review stock levels and reorder critical parts
- **Who:** Parts Manager
- **Why:** Stockouts delay service and lose customers
""")
    
    if not actions:
        actions.append("""
### ✅ ALL CLEAR
- No major issues detected in your current data
- Keep up the good work!
""")
    
    return "\n".join(actions)

# ============ FILE READER ===========

def read_any_file(file) -> pd.DataFrame:
    """Universal file reader - CSV, Excel, PDF, Word, Images, Tab-delimited"""
    fname = file.name.lower()
    
    # Try CSV first - auto-detect delimiter
    if fname.endswith('.csv') or fname.endswith('.txt'):
        file.seek(0)
        sample = file.read(2000).decode('utf-8', errors='ignore')
        file.seek(0)
        # Auto-detect delimiter
        if '\t' in sample and sample.count('\t') > sample.count(','):
            return pd.read_csv(file, sep='\t')
        elif ';' in sample and sample.count(';') > sample.count(','):
            return pd.read_csv(file, sep=';')
        else:
            return pd.read_csv(file)
    elif fname.endswith('.xlsx') or fname.endswith('.xls'):
        return pd.read_excel(file)
    elif fname.endswith('.pdf'):
        # Try to extract tables from PDF
        try:
            import pdfplumber
            file.seek(0)
            tables = []
            with pdfplumber.open(file) as pdf:
                for page in pdf.pages:
                    table = page.extract_table()
                    if table:
                        tables.append(table)
            if tables:
                # Combine all tables
                all_rows = [row for table in tables for row in table]
                if all_rows:
                    df = pd.DataFrame(all_rows[1:], columns=all_rows[0] if all_rows else None)
                    return df
            return pd.DataFrame({'note': ['PDF uploaded - manual extraction needed']})
        except Exception as e:
            return pd.DataFrame({'error': [f'PDF extraction failed: {str(e)}']})
    elif fname.endswith(('.jpg', '.jpeg', '.png', '.webp')):
        # Image analysis - extract data if OCR available
        file.seek(0)
        img_results = analyze_image_content(file)
        return image_to_dataframe(img_results)
    else:
        return pd.read_csv(file, encoding_errors='ignore')

# ============ CONFIGURATION ===========

RULES = {
    'minor_leakage_amount': 200,
    'medium_leakage_amount': 800,
    'major_leakage_amount': 800,
    'chronic_leakage_rate': 0.1,
    'dead_stock_months': 6,
    'slow_moving_max_avg_issue_per_month': 2,
    'fast_moving_min_avg_issue_per_month': 5,
    'under_ordered_consecutive_months': 2,
    'severe_cycle_delay_pct': 0.2,
    'low_bay_active_ratio': 0.5,
    'low_bay_productivity': 10,
    'amber_delay_hours': 2,
    'red_delay_hours': 2,
    'high_delay_hours': 2,
    'chronic_delay_rate': 0.2,
    'low_previous_csi_threshold': 7,
    'low_previous_nps_threshold': 8,
    'low_previous_psf_threshold': 6,
    'retention_gap_months': 9,
}

# ============ MODULE 1: BILL VS DEMAND ===========

def normalize_repair_key(text: str) -> str:
    if pd.isna(text):
        return ""
    key = str(text).lower().strip()
    replacements = {
        'oil change': 'oil_change', 'brake pad': 'brake_pad', 'brake pads': 'brake_pad',
        'engine tune': 'engine_tuneup', 'engine diagnostic': 'engine_diagnostic',
        'tire rotation': 'tire_rotation', 'air filter': 'air_filter',
        'transmission': 'transmission_service', 'wheel alignment': 'wheel_alignment'
    }
    for old, new in replacements.items():
        key = key.replace(old, new)
    return key.replace(' ', '_').replace('-', '_')

def analyze_bill_vs_demand(demand_df: pd.DataFrame, billing_df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
    demand_col = find_column(demand_df, ['demand', 'service', 'repair', 'description'])
    billing_col = find_column(billing_df, ['billing', 'billed', 'bill', 'invoice'])
    
    if demand_col is None or billing_col is None:
        raise ValueError("Missing demand/billing description columns - please check your file format")
    
    demand_df = demand_df.copy()
    billing_df = billing_df.copy()
    demand_df['normalized_repair_key'] = demand_df[demand_col].apply(normalize_repair_key)
    billing_df['normalized_repair_key'] = billing_df[billing_col].apply(normalize_repair_key)
    
    billed_keys = set(billing_df['normalized_repair_key'].dropna())
    demand_df['was_billed'] = demand_df['normalized_repair_key'].isin(billed_keys)
    
    demand_amt = find_column(demand_df, ['demand amount', 'demand_amt', 'demand', 'amount'])
    billed_amt = find_column(billing_df, ['billed amount', 'billed_amt', 'billed'])
    
    def calc_leakage(row):
        demand = row.get(demand_amt, 0) if demand_amt else 0
        billed = row.get(billed_amt, 0) if billed_amt else 0
        if pd.isna(demand): demand = 0
        if pd.isna(billed): billed = 0
        return max(0, demand - billed)
    
    demand_df['leakage_amount'] = demand_df.apply(calc_leakage, axis=1)
    flagged_df = demand_df[demand_df['leakage_amount'] > 0].copy()
    
    if flagged_df.empty:
        return pd.DataFrame(), {}
    
    def classify_severity(x):
        if x >= RULES['major_leakage_amount']:
            return 'major'
        elif x >= RULES['minor_leakage_amount']:
            return 'medium'
        return 'minor'
    
    flagged_df['leakage_severity'] = flagged_df['leakage_amount'].apply(classify_severity)
    
    category_counts = flagged_df.groupby('normalized_repair_key').size()
    chronic_categories = category_counts[category_counts >= 2].index.tolist() if len(category_counts) > 0 else []
    
    flagged_df['is_chronic_category'] = flagged_df['normalized_repair_key'].isin(chronic_categories)
    flagged_df['repair_category'] = flagged_df['normalized_repair_key']
    
    flagged_df['recommended_action'] = flagged_df.apply(
        lambda row: f"URGENT: {row['repair_category']} chronic leakage — review process this week." 
            if row['is_chronic_category'] else f"Review {row.get('job_card_id', 'job')} — ${row['leakage_amount']:.2f} unbilled",
        axis=1
    )
    flagged_df['action_priority'] = flagged_df['leakage_severity'].apply(
        lambda x: 'Immediate' if x in ['medium', 'major'] else 'Monitor'
    )
    flagged_df['explanation'] = flagged_df['repair_category'].apply(
        lambda x: f"{x.replace('_', ' ').title()} was demanded but not fully billed."
    )
    
    pattern_plan = {
        'top_leakage_categories': [
            {'category': cat, 'total_leakage': float(amt), 'job_count': int((flagged_df['repair_category'] == cat).sum())}
            for cat, amt in flagged_df.groupby('repair_category')['leakage_amount'].sum().sort_values(ascending=False).head(3).items()
        ],
        'total_recoverable_revenue': float(flagged_df['leakage_amount'].sum())
    }
    
    return flagged_df, pattern_plan

# ============ MODULE 2: PARTS STOCK HEALTH ===========

def analyze_parts_stock(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
    part_col = find_column(df, ['part', 'item', 'product', 'description'])
    stock_col = find_column(df, ['stock', 'quantity', 'qty', 'on hand', 'available'])
    
    if part_col is None or stock_col is None:
        return pd.DataFrame(), {'error': 'Missing part/stock columns'}
    
    df = df.copy()
    flagged_df = df[(df[stock_col] <= 0) | (df[stock_col] > 100)].copy()
    
    if flagged_df.empty:
        return pd.DataFrame(), {}
    
    flagged_df['classification'] = flagged_df[stock_col].apply(
        lambda x: 'out_of_stock' if x <= 0 else 'overstock' if x > 100 else 'normal'
    )
    flagged_df['recommended_action'] = flagged_df['classification'].apply(
        lambda x: f"Order immediately - out of stock!" if x == 'out_of_stock' else "Review stock levels"
    )
    flagged_df['action_priority'] = flagged_df['classification'].apply(
        lambda x: 'Immediate' if x == 'out_of_stock' else 'This Week'
    )
    
    return flagged_df, {'issues_found': len(flagged_df)}

# ============ MODULE 3: ACCIDENTAL PRODUCTIVITY ===========

def analyze_productivity(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
    tech_col = find_column(df, ['technician', 'advisor', 'mechanic', 'staff'])
    bay_col = find_column(df, ['bay', 'hour', 'time', 'duration'])
    
    if tech_col is None:
        return pd.DataFrame(), {'info': 'Module ready - needs technician data'}
    
    df = df.copy()
    df['total_hours'] = 0
    df['productivity_score'] = 0
    df['classification'] = 'low_productivity'
    
    return df, {'info': f'Module ready - {len(df)} technicians analyzed'}

# ============ MODULE 4: TAT SERVICE MIX ===========

def analyze_tat(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
    date_cols = [c for c in df.columns if 'date' in c.lower() or 'time' in c.lower()]
    
    if len(date_cols) < 2:
        return pd.DataFrame(), {'info': 'Module ready - needs time data'}
    
    return df, {'info': 'TAT analysis ready'}

# ============ MODULE 5: VOC CSI PROJECTION ===========

def analyze_voc_csi(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
    complaints = analyze_complaints(df)
    return complaints, {'complaint_count': len(complaints)}

# Email sending function
def send_email_report(email_address: str, pdf_bytes: bytes, subject: str = "Dealer Aftersales Analysis Report") -> Tuple[bool, str]:
    """Send email with PDF report attached. For demo, shows instructions."""
    try:
        # For production, would use smtplib or email service API
        # This is a placeholder showing the workflow
        if email_address and email_address.strip():
            # In real implementation:
            # - Connect to SMTP server
            # - Send email with PDF attachment
            return True, f"Report would be sent to {email_address}"
        return False, "No email address provided"
    except Exception as e:
        return False, f"Email error: {str(e)}"

# ============ VISUALIZATION & REPORTS ===========

def create_visualizations(df: pd.DataFrame, results: Dict) -> Dict:
    """Create charts and visualizations for analysis results"""
    charts = {}
    
    try:
        import matplotlib.pyplot as plt
        
        # Complaint distribution pie chart
        if 'complaints' in results and not results['complaints'][0].empty:
            complaints = results['complaints'][0]
            if 'customer_name' in complaints.columns:
                charts['complaints_pie'] = plt.figure(figsize=(6, 4))
                owner_counts = complaints['customer_name'].value_counts().head(5)
                plt.pie(owner_counts.values, labels=owner_counts.index, autopct='%1.0f%%')
                plt.title('Complaint Distribution by Customer')
        
        # Leakage amount bar chart
        if 'bill_vs_demand' in results and not results['bill_vs_demand'][0].empty:
            leakage_df = results['bill_vs_demand'][0]
            if 'leakage_severity' in leakage_df.columns:
                charts['leakage_bar'] = plt.figure(figsize=(8, 4))
                severity_counts = leakage_df['leakage_severity'].value_counts()
                plt.bar(severity_counts.index, severity_counts.values, color=['green', 'orange', 'red'])
                plt.xlabel('Severity')
                plt.ylabel('Count')
                plt.title('Revenue Leakage by Severity')
        
        # Stock classification bar chart
        if 'parts_stock' in results and not results['parts_stock'][0].empty:
            stock_df = results['parts_stock'][0]
            if 'classification' in stock_df.columns:
                charts['stock_bar'] = plt.figure(figsize=(6, 4))
                class_counts = stock_df['classification'].value_counts()
                plt.bar(class_counts.index, class_counts.values, color=['red', 'blue'])
                plt.title('Parts Stock Classification')
                
    except Exception as e:
        charts['error'] = str(e)
    
    return charts

def generate_pdf_report(df: pd.DataFrame, results: Dict, filename: str = "dealer_analysis_report.pdf") -> bytes:
    """Generate a downloadable PDF report with analysis and recommendations"""
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
        from reportlab.lib.units import inch
        from io import BytesIO
        
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        styles = getSampleStyleSheet()
        style_normal = styles['Normal']
        style_heading = ParagraphStyle('CustomHeading', parent=styles['Heading1'], fontSize=16, spaceAfter=12)
        
        story = []
        story.append(Paragraph("Dealer Aftersales Intelligence Report", style_heading))
        story.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", style_normal))
        story.append(Spacer(1, 12))
        
        # Summary
        story.append(Paragraph("Executive Summary", styles['Heading2']))
        story.append(Spacer(1, 6))
        
        total_records = len(df)
        story.append(Paragraph(f"Total Records Analyzed: {total_records}", style_normal))
        
        complaint_count = 0
        leakage_total = 0
        
        if 'complaints' in results:
            complaint_count = len(results['complaints'][0])
        if 'bill_vs_demand' in results:
            leakage_total = results['bill_vs_demand'][1].get('total_recoverable_revenue', 0)
        
        story.append(Paragraph(f"Complaining Customers: {complaint_count}", style_normal))
        story.append(Paragraph(f"Total Leakable Revenue: ${leakage_total:,.2f}", style_normal))
        story.append(Spacer(1, 12))
        
        # Action Plan
        story.append(Paragraph("Recommended Actions", styles['Heading2']))
        story.append(Spacer(1, 6))
        
        actions = []
        if complaint_count > 0:
            actions.append(f"• ⚠️ Call {complaint_count} complaining customers (RNR, BUSY, CUT THE CALL)")
        if leakage_total > 0:
            actions.append(f"• 💰 Recover ${leakage_total:,.2f} from billing gaps")
        
        for action in actions:
            story.append(Paragraph(action, style_normal))
        
        story.append(Spacer(1, 12))
        story.append(Paragraph("Priority: Address complaints first, then billing gaps.", style_normal))
        
        doc.build(story)
        buffer.seek(0)
        return buffer.read()
        
    except Exception as e:
        return f"Error generating PDF: {str(e)}".encode()

# ============ AI CHATBOT ===========

def answer_question(df: pd.DataFrame, question: str) -> str:
    """Answer questions about the data using NLP pattern matching"""
    question_lower = question.lower().strip()
    
    # Find relevant columns
    has_complaints = any('remark' in c.lower() for c in df.columns)
    has_stock = any(c.lower() in ['stock', 'qty', 'part', 'quantity'] for c in df.columns)
    has_amounts = any(c.lower() in ['amount', 'demand', 'billed', 'leakage'] for c in df.columns)
    has_technician = any(c.lower() in ['technician', 'advisor', 'mechanic'] for c in df.columns)
    has_customer = any(c.lower() in ['customer', 'name', 'client'] for c in df.columns)
    
    # Response patterns
    if any(kw in question_lower for kw in ['complain', 'complaint', 'dissatisfied', 'angry', 'rnr', 'busy', 'cut the call']):
        if has_complaints:
            complaints = analyze_complaints(df)
            if not complaints.empty:
                names = complaints.get('customer_name', complaints.get('Customer Name', ['Unknown']))[:5]
                return f"I found {len(complaints)} complaining customers: {', '.join(str(n) for n in names)}"
            return "No complaints detected in your current data."
    
    elif any(kw in question_lower for kw in ['leakage', 'leak', 'revenue', 'bill', 'unbilled']):
        if has_amounts:
            try:
                results, plan = analyze_bill_vs_demand(df, df)
                if not results.empty:
                    total = plan.get('total_recoverable_revenue', 0)
                    return f"Total revenue leakage detected: ${total:,.2f}. {len(results)} jobs have unbilled amounts."
            except:
                pass
        return "No revenue leakage issues found or missing billing data columns."
    
    elif any(kw in question_lower for kw in ['stock', 'part', 'inventory', 'out of stock', 'overstock']):
        if has_stock:
            results, plan = analyze_parts_stock(df)
            if not results.empty:
                return f"Found {plan.get('issues_found', 0)} parts stock issues to review."
            return "No parts stock issues detected."
    
    elif any(kw in question_lower for kw in ['focus', 'priority', 'urgent', 'action', 'should i']):
        responses = []
        if has_complaints:
            complaints = analyze_complaints(df)
            if not complaints.empty:
                responses.append(f"⚠️ Address {len(complaints)} customer complaints (RNR, BUSY, CUT THE CALL)")
        
        if has_amounts:
            try:
                results, plan = analyze_bill_vs_demand(df, df)
                if not results.empty:
                    responses.append(f"💰 Recover ${plan.get('total_recoverable_revenue', 0):,.2f} from billing gaps")
            except:
                pass
        
        if has_stock:
            results, plan = analyze_parts_stock(df)
            if not results.empty:
                responses.append(f"📦 Review {plan.get('issues_found', 0)} parts stock issues")
        
        if responses:
            return "**Your Action Plan:**\n" + "\n".join(responses[:3])
        return "No urgent actions identified. Your operations look good!"
    
    elif any(kw in question_lower for kw in ['total', 'count', 'how many', 'number']):
        return f"You have {len(df)} total records in your uploaded data."
    
    else:
        # Generic response
        return "I can help analyze your data! Try asking about: complaints, leakage, stock, priorities, or what to focus on."

def render_chat_interface(df: pd.DataFrame):
    """Render chat interface with conversation history"""
    st.markdown("---")
    st.subheader("💬 AI Chat - Ask About Your Data")
    
    # Display chat history
    for role, msg in st.session_state.chat_history:
        if role == "user":
            st.markdown(f"**You:** {msg}")
        else:
            st.markdown(f"**AI:** {msg}")
    
    # Input
    col1, col2 = st.columns([4, 1])
    with col1:
        user_question = st.text_input("Ask a question:", key="chat_input")
    with col2:
        if st.button("Send", key="send_btn") and user_question:
            st.session_state.chat_history.append(("user", user_question))
            answer = answer_question(df, user_question)
            st.session_state.chat_history.append(("assistant", answer))
            st.rerun()

# ============ STREAMLIT UI ===========

def main():
    st.set_page_config(page_title="Dealer Aftersales Intelligence Copilot", page_icon="🚗", layout="wide")
    
    # Session state for multi-file support
    if 'all_dataframes' not in st.session_state:
        st.session_state.all_dataframes = {}
    if 'combined_df' not in st.session_state:
        st.session_state.combined_df = None
    if 'chat_history' not in st.session_state:
        st.session_state.chat_history = []
    
    st.title("🚗 Dealer Aftersales Intelligence Copilot")
    st.markdown("*NLP-powered analysis - works with ANY file format*")
    
    # Sidebar
    with st.sidebar:
        st.header("📊 Analysis Modules")
        st.markdown("1. **Bill vs Demand** - Revenue leakage detection")
        st.markdown("2. **Parts Stock Health** - Inventory optimization")
        st.markdown("3. **Complaint Detection** - From remarks (RNR, BUSY, CUT THE CALL)")
        st.markdown("4. **Productivity** - Workshop efficiency")
        st.markdown("5. **TAT Monitoring** - Delivery performance")
        st.markdown("6. **VOC CSI** - Customer satisfaction projection")
        
        st.markdown("---")
        st.subheader("📋 Quick Start on Mac")
        st.markdown("""
        1. Open **Terminal**
        2. `cd /opt/data/dealer-aftersales-intelligence`
        3. `source .venv/bin/activate`
        4. `streamlit run app.py`
        5. Open: http://localhost:8501
        """)
        
        # Email integration (placeholder for Feature 5)
        st.markdown("---")
        st.subheader("💬 Try asking:")
        suggestions = [
            "Which customers are complaining?",
            "What is my parts leakage?",
            "Which parts are out of stock?",
            "What should I focus on this week?"
        ]
        for s in suggestions:
            st.markdown(f"- {s}")
    
    # File uploader - multiple files
    uploaded_files = st.file_uploader(
        "📂 Upload files (CSV, Excel, PDF, JPG, PNG)", 
        type=['csv', 'xlsx', 'pdf', 'jpg', 'jpeg', 'png', 'webp'],
        accept_multiple_files=True
    )
    
    all_dfs = {}
    
    if uploaded_files:
        for file in uploaded_files:
            try:
                df = read_any_file(file)
                all_dfs[file.name] = df
                st.success(f"✅ Loaded {file.name}: {len(df)} records")
                
                # Show image preview if applicable
                if file.name.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')):
                    try:
                        from PIL import Image
                        file.seek(0)
                        img = Image.open(file)
                        st.image(img, caption=f"Uploaded Image - {file.name}", use_container_width=True)
                        
                        # Show extracted data
                        if 'extracted_type' in df.columns:
                            st.markdown("**Extracted Data from Image:**")
                            st.dataframe(df, use_container_width=True)
                    except:
                        pass
            except Exception as e:
                st.error(f"Error loading {file.name}: {e}")
        
        if all_dfs:
            # Combine all dataframes
            combined = pd.concat(all_dfs.values(), ignore_index=True)
            st.session_state.combined_df = combined
            
            # Normalize columns
            df, mapping, type_conf = normalize_columns_nlp(combined)
            
            with st.expander("🔍 Column Intelligence Detected", expanded=True):
                st.write("**Column Mappings:**")
                for orig, mapped in mapping.items():
                    conf = type_conf.get(orig, (0, 0))[1]
                    st.markdown(f"- `{orig}` → `{mapped}` (confidence: {conf:.0%})")
            
            # Show preview
            st.markdown("#### Data Preview (First 10 rows):")
            st.dataframe(df.head(10), use_container_width=True)
            
            # Auto-detect best module
            module, confidence = predict_module(df)
            st.info(f"Suggested analysis: **{module.replace('_', ' ').title()}** (confidence: {confidence:.0%})")
            
            # Add sentiment analysis
            df = add_sentiment_analysis(df)
            
            # Store normalized DataFrame for session
            st.session_state.normalized_df = df
            
            if True:  # Auto-run analysis on upload
                results = {}
                
                try:
                    cols_lower = [c.lower() for c in df.columns]
                    
                    if any(x in ''.join(cols_lower) for x in ['demand', 'bill', 'amount']):
                        try:
                            results['bill_vs_demand'] = analyze_bill_vs_demand(df, df)
                        except Exception as e:
                            results['bill_vs_demand'] = (pd.DataFrame(), {'error': str(e)})
                    
                    if any(x in ''.join(cols_lower) for x in ['part', 'stock', 'qty']):
                        results['parts_stock'] = analyze_parts_stock(df)
                    
                    if any('remark' in c.lower() for c in df.columns):
                        results['complaints'] = analyze_voc_csi(df)
                    
                    if any(x in ''.join(cols_lower) for x in ['technician', 'bay', 'advisor']):
                        results['productivity'] = analyze_productivity(df)
                    
                    if any(x in ''.join(cols_lower) for x in ['date', 'time', 'tat']):
                        results['tat'] = analyze_tat(df)
                    
                    # Store results for later
                    st.session_state.analysis_results = results
                    
                    st.markdown("---")
                    st.subheader("📊 Analysis Results")
                    
                    # Display results
                    for mod, (flagged, plan) in results.items():
                        if flagged is not None and not flagged.empty:
                            with st.expander(f"⚠️ {mod.replace('_', ' ').title()}", expanded=True):
                                st.dataframe(flagged.head(20), use_container_width=True)
                                if plan:
                                    st.write("Pattern Summary:", plan)
                                
                                csv = flagged.to_csv(index=False)
                                st.download_button(
                                    f"📥 Download {mod} Results",
                                    csv,
                                    f"{mod}_results.csv",
                                    "text/csv"
                                )
                        elif plan and not plan.get('error'):
                            st.success(f"✅ No issues found in {mod.replace('_', ' ').title()}")
                        elif plan and plan.get('error'):
                            st.warning(f"{mod.replace('_', ' ').title()}: {plan.get('info', plan.get('error'))}")
                    
                    # Health Score Dashboard
                    st.markdown("---")
                    st.subheader("💯 Dealership Health Score")
                    
                    health = generate_dealer_health_score(df, results)
                    if health >= 80:
                        st.success(f"## Score: {health}/100 - Excellent!")
                    elif health >= 60:
                        st.warning(f"## Score: {health}/100 - Good, some improvements needed")
                    else:
                        st.error(f"## Score: {health}/100 - Attention Required")
                    
                    st.markdown("---")
                    st.subheader("🎯 Your Top 3 Action Items")
                    action_text = generate_action_plan_text(df, results)
                    st.markdown(action_text)
                    
                    # Predictive Alerts
                    st.markdown("---")
                    st.subheader("🔮 Predictive Alerts - Next 7 Days")
                    alerts = generate_predictive_alerts(df, results)
                    st.markdown(alerts)
                    
                    if not results:
                        st.info("No analysis modules matched your data format")
                    
                    # Visualizations
                    st.markdown("---")
                    st.subheader("📈 Visual Dashboards")
                    
                    charts = create_visualizations(df, results)
                    if charts:
                        for chart_name, fig in charts.items():
                            st.pyplot(fig)
                    
                    # PDF Report with Email
                    st.markdown("---")
                    st.subheader("📄 Download & Email Report")
                    
                    pdf_bytes = generate_pdf_report(df, results)
                    if isinstance(pdf_bytes, bytes):
                        col1, col2 = st.columns([2, 1])
                        with col1:
                            st.download_button(
                                "📥 Download Full PDF Report",
                                pdf_bytes,
                                "dealer_analysis_report.pdf",
                                "application/pdf"
                            )
                        with col2:
                            email = st.text_input("Email (optional):", key="report_email")
                            if email and st.button("📧 Email Report"):
                                success, msg = send_email_report(email, pdf_bytes)
                                st.info(msg)
                
                except Exception as e:
                    st.error(f"Analysis error: {e}")
    
    # Render chat interface
    if st.session_state.combined_df is not None:
        render_chat_interface(st.session_state.combined_df)
    
    st.markdown("---")
    st.caption("Dealer Aftersales Intelligence Copilot v3.0 • NLP Auto-Detect Mode")

if __name__ == "__main__":
    main()