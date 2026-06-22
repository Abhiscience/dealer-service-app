#!/usr/bin/env python3
"""Quick test to verify the dealer app works correctly"""
import pandas as pd
from io import StringIO

# Load all functions from app
exec(open('app.py').read().split('def main')[0])

# Your exact data format (tab-separated)
data = """srl no	Job Card No	Customer Name	Mobile No	Mobile No	registration no	Model	Sale Date	S.A	Service Type	Bill Date	BOT CALL	CCE  REMARK	WM  REMARK
131	JC24004590	VAISHALI  JOSHI	XXXXXX6441	7000786441	MP09DP7767	NEW CIAZ PETROL	30/06/24 17:16	VIRENDRA SOLANKI	FR2	04/11/24 18:12	Good	dashbaord noise issue not solved	call done 4 no given 
241	JC24004832	VAIBHAV  SONTAKKE	XXXXXX8575	8878758575	MP09WK3577	MARUTI BALENO PETROL	02/11/21 20:39	VIRENDRA SOLANKI	PMS	14/11/24 18:14	#N/A	RNR/ OFFER ISSUE & WORK NOT PROEPR  /CUT THE CALL/RNR 	Poor customer rated poor and gave 4 marks also, why it was not detected ???"""

print("=" * 50)
print("TESTING YOUR DEALER DATA")
print("=" * 50)

# Simulate what the app does
df = pd.read_csv(StringIO(data), sep='\t')
print(f"1. Raw columns: {list(df.columns)}")

normalized, mapping, _ = normalize_columns_nlp(df)
print(f"2. Normalized columns: {list(normalized.columns)}")

df2 = add_sentiment_analysis(normalized)
print(f"3. After sentiment analysis added")

results = {'complaints': analyze_voc_csi(df2)}
complaint_df = results['complaints'][0]

print(f"4. Complaints detected: {len(complaint_df)}")
if len(complaint_df) > 0:
    print(f"   Customers: {complaint_df['customer_name'].tolist()}")

health = generate_dealer_health_score(df2, results)
print(f"5. HEALTH SCORE: {health}/100")

if len(complaint_df) == 2 and health == 90:
    print("\n✅ SUCCESS! App works correctly - 2 complaints, score 90/100")
else:
    print(f"\n❌ Issue - Expected 2 complaints and 90/100 score")