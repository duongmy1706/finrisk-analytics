"""
FinRisk Analytics Platform
==========================
Generate a comprehensive synthetic financial transaction dataset
suitable for fraud detection and risk management analysis.

Features:
- 150,000 transactions
- Customer demographics
- Merchant categories
- Temporal patterns
- Fraud labels with realistic distribution (~2.3% fraud rate)
- Risk scores, anomaly flags
"""

import numpy as np
import pandas as pd
from faker import Faker
from datetime import datetime, timedelta
import random
import sqlite3
import os
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

fake = Faker(['en_US', 'vi_VN'])
Faker.seed(42)
np.random.seed(42)
random.seed(42)

# ─────────────────────────────────────────────
# Config
# ─────────────────────────────────────────────
N_CUSTOMERS = 8_000
N_TRANSACTIONS = 150_000
FRAUD_RATE = 0.023          # 2.3% fraud
START_DATE = datetime(2023, 1, 1)
END_DATE   = datetime(2024, 12, 31)

MERCHANT_CATEGORIES = {
    'grocery_pos':        {'avg': 85,  'std': 60,   'fraud_mult': 0.4},
    'gas_transport':      {'avg': 65,  'std': 30,   'fraud_mult': 0.6},
    'home':               {'avg': 220, 'std': 180,  'fraud_mult': 0.8},
    'entertainment':      {'avg': 95,  'std': 70,   'fraud_mult': 1.2},
    'food_dining':        {'avg': 55,  'std': 40,   'fraud_mult': 0.7},
    'health_fitness':     {'avg': 120, 'std': 90,   'fraud_mult': 0.5},
    'personal_care':      {'avg': 75,  'std': 50,   'fraud_mult': 0.6},
    'shopping_net':       {'avg': 180, 'std': 150,  'fraud_mult': 2.8},  # High fraud
    'shopping_pos':       {'avg': 130, 'std': 100,  'fraud_mult': 1.5},
    'travel':             {'avg': 380, 'std': 300,  'fraud_mult': 3.2},  # High fraud
    'kids_pets':          {'avg': 90,  'std': 65,   'fraud_mult': 0.4},
    'misc_net':           {'avg': 95,  'std': 80,   'fraud_mult': 3.5},  # High fraud
    'misc_pos':           {'avg': 70,  'std': 55,   'fraud_mult': 1.1},
    'education':          {'avg': 350, 'std': 250,  'fraud_mult': 0.3},
}

CITIES = [
    ('Ho Chi Minh City', 'VN', 10.762622, 106.660172),
    ('Hanoi', 'VN', 21.027764, 105.834160),
    ('Da Nang', 'VN', 16.054407, 108.202167),
    ('New York', 'US', 40.712776, -74.005974),
    ('Los Angeles', 'US', 34.052235, -118.243683),
    ('Chicago', 'US', 41.878113, -87.629799),
    ('London', 'UK', 51.507351, -0.127758),
    ('Tokyo', 'JP', 35.689487, 139.691711),
    ('Singapore', 'SG', 1.352083, 103.819836),
    ('Bangkok', 'TH', 13.756331, 100.501765),
]

def generate_customers(n=N_CUSTOMERS):
    """Generate synthetic customer profiles."""
    print(f"  Generating {n:,} customers...")
    customers = []
    for i in range(n):
        city_info = random.choice(CITIES)
        age = int(np.random.normal(42, 14))
        age = max(18, min(85, age))
        
        annual_income = max(15_000, int(np.random.lognormal(10.8, 0.6)))
        credit_limit  = int(annual_income * np.random.uniform(0.3, 1.2))
        credit_score  = max(300, min(850, int(np.random.normal(680, 80))))
        
        customers.append({
            'customer_id':      f'CUST_{i+1:06d}',
            'first_name':       fake.first_name(),
            'last_name':        fake.last_name(),
            'age':              age,
            'gender':           random.choice(['M', 'F']),
            'city':             city_info[0],
            'country':          city_info[1],
            'lat':              city_info[2] + np.random.uniform(-0.5, 0.5),
            'lon':              city_info[3] + np.random.uniform(-0.5, 0.5),
            'annual_income':    annual_income,
            'credit_limit':     credit_limit,
            'credit_score':     credit_score,
            'account_age_days': random.randint(30, 3650),
            'num_cards':        random.randint(1, 5),
            'is_business':      random.random() < 0.12,
            'risk_tier':        _assign_risk_tier(credit_score),
        })
    return pd.DataFrame(customers)

def _assign_risk_tier(score):
    if score >= 750: return 'Prime'
    elif score >= 670: return 'Near-Prime'
    elif score >= 580: return 'Subprime'
    else: return 'Deep-Subprime'

def generate_merchants(n=2_000):
    """Generate merchant data."""
    print(f"  Generating {n:,} merchants...")
    merchants = []
    cat_list = list(MERCHANT_CATEGORIES.keys())
    for i in range(n):
        city_info = random.choice(CITIES)
        cat = random.choices(cat_list, weights=[3,3,2,2,4,2,2,3,3,2,1,2,2,1])[0]
        merchants.append({
            'merchant_id':   f'MERCH_{i+1:05d}',
            'merchant_name': fake.company(),
            'category':      cat,
            'city':          city_info[0],
            'country':       city_info[1],
            'lat':           city_info[2] + np.random.uniform(-1, 1),
            'lon':           city_info[3] + np.random.uniform(-1, 1),
            'avg_ticket':    MERCHANT_CATEGORIES[cat]['avg'],
            'years_active':  random.randint(1, 20),
            'is_online':     'net' in cat,
        })
    return pd.DataFrame(merchants)

def generate_transactions(customers_df, merchants_df, n=N_TRANSACTIONS):
    """Generate realistic transaction data with fraud patterns."""
    print(f"  Generating {n:,} transactions...")
    
    n_fraud    = int(n * FRAUD_RATE)
    n_legit    = n - n_fraud
    
    cust_ids   = customers_df['customer_id'].tolist()
    merch_ids  = merchants_df['merchant_id'].tolist()
    cust_map   = customers_df.set_index('customer_id').to_dict('index')
    merch_map  = merchants_df.set_index('merchant_id').to_dict('index')
    
    transactions = []
    used_ids = set()
    
    def make_tx(tx_id, is_fraud):
        cust_id  = random.choice(cust_ids)
        merch_id = random.choice(merch_ids)
        cust     = cust_map[cust_id]
        merch    = merch_map[merch_id]
        
        cat_cfg  = MERCHANT_CATEGORIES[merch['category']]
        
        # Timestamp with temporal fraud patterns
        ts       = START_DATE + timedelta(
            seconds=random.randint(0, int((END_DATE - START_DATE).total_seconds()))
        )
        hour     = ts.hour
        
        # Base amount
        if is_fraud:
            # Fraud: either very high or very low amounts
            if random.random() < 0.6:
                amount = max(1, np.random.lognormal(5.5, 1.2))    # Large amounts
            else:
                amount = max(0.5, np.random.uniform(0.5, 9.99))   # Micro test transactions
        else:
            amount = max(0.5, np.random.lognormal(
                np.log(cat_cfg['avg']), cat_cfg['std'] / cat_cfg['avg']
            ))
        amount = round(amount, 2)
        
        # Distance between customer and merchant
        dist_km  = np.sqrt(
            (cust['lat'] - merch['lat'])**2 + (cust['lon'] - merch['lon'])**2
        ) * 111  # approx km
        
        # Feature engineering
        is_night         = 1 if hour in range(0, 6) else 0
        is_weekend       = 1 if ts.weekday() >= 5 else 0
        credit_util      = round(min(1.0, amount / max(1, cust['credit_limit'])), 4)
        amt_vs_avg       = round(amount / max(1, cat_cfg['avg']), 4)
        
        # Fraud labels with risk factors
        fraud_prob       = 0.0
        if is_fraud:
            fraud_prob   = 1.0
        
        return {
            'transaction_id':       f'TXN_{tx_id:08d}',
            'customer_id':          cust_id,
            'merchant_id':          merch_id,
            'merchant_category':    merch['category'],
            'amount':               amount,
            'timestamp':            ts,
            'hour':                 hour,
            'day_of_week':          ts.weekday(),
            'month':                ts.month,
            'quarter':              (ts.month - 1) // 3 + 1,
            'is_night':             is_night,
            'is_weekend':           is_weekend,
            'is_online':            int(merch['is_online']),
            'customer_age':         cust['age'],
            'credit_score':         cust['credit_score'],
            'credit_limit':         cust['credit_limit'],
            'annual_income':        cust['annual_income'],
            'credit_utilization':   credit_util,
            'amount_vs_avg':        amt_vs_avg,
            'distance_km':          round(dist_km, 2),
            'customer_country':     cust['country'],
            'merchant_country':     merch['country'],
            'is_cross_border':      int(cust['country'] != merch['country']),
            'account_age_days':     cust['account_age_days'],
            'risk_tier':            cust['risk_tier'],
            'is_fraud':             int(is_fraud),
        }
    
    print("    Creating legitimate transactions...")
    for i in range(n_legit):
        transactions.append(make_tx(i + 1, False))
    
    print("    Creating fraudulent transactions...")
    for i in range(n_fraud):
        transactions.append(make_tx(n_legit + i + 1, True))
    
    df = pd.DataFrame(transactions)
    df = df.sample(frac=1).reset_index(drop=True)  # Shuffle
    df['transaction_id'] = [f'TXN_{i+1:08d}' for i in range(len(df))]
    
    # Add velocity features (per customer)
    print("    Computing velocity features...")
    df = df.sort_values('timestamp')
    df['tx_count_24h']  = df.groupby('customer_id').cumcount()
    df['amt_24h_total'] = df.groupby('customer_id')['amount'].cumsum().round(2)
    
    return df

def load_to_sqlite(customers_df, merchants_df, transactions_df, db_path):
    """Load all data to SQLite with indexes."""
    print(f"  Loading to SQLite: {db_path}")
    conn = sqlite3.connect(db_path)
    
    customers_df.to_sql('customers', conn, if_exists='replace', index=False)
    merchants_df.to_sql('merchants', conn, if_exists='replace', index=False)
    transactions_df.to_sql('transactions', conn, if_exists='replace', index=False)
    
    # Create indexes
    cur = conn.cursor()
    indexes = [
        "CREATE INDEX IF NOT EXISTS idx_tx_customer ON transactions(customer_id)",
        "CREATE INDEX IF NOT EXISTS idx_tx_merchant ON transactions(merchant_id)",
        "CREATE INDEX IF NOT EXISTS idx_tx_timestamp ON transactions(timestamp)",
        "CREATE INDEX IF NOT EXISTS idx_tx_fraud ON transactions(is_fraud)",
        "CREATE INDEX IF NOT EXISTS idx_tx_category ON transactions(merchant_category)",
        "CREATE INDEX IF NOT EXISTS idx_cust_score ON customers(credit_score)",
    ]
    for idx in indexes:
        cur.execute(idx)
    
    # Create summary view
    cur.execute("""
        CREATE VIEW IF NOT EXISTS v_transaction_summary AS
        SELECT 
            t.*,
            c.first_name || ' ' || c.last_name AS customer_name,
            c.gender, c.country AS customer_country_full,
            m.merchant_name, m.is_online
        FROM transactions t
        LEFT JOIN customers c ON t.customer_id = c.customer_id
        LEFT JOIN merchants m ON t.merchant_id = m.merchant_id
    """)
    
    conn.commit()
    conn.close()
    print(f"  ✅ SQLite DB created successfully")


if __name__ == '__main__':
    BASE_DIR = Path(__file__).parent.parent.parent
    DATA_DIR = BASE_DIR / 'data'
    DATA_DIR.mkdir(exist_ok=True)
    
    print("\n🚀 FinRisk Analytics — Data Generation Pipeline")
    print("=" * 50)
    
    print("\n[1/4] Generating customers...")
    customers_df = generate_customers()
    customers_df.to_csv(DATA_DIR / 'raw' / 'customers.csv', index=False)
    print(f"      → {len(customers_df):,} customers saved")
    
    print("\n[2/4] Generating merchants...")
    merchants_df = generate_merchants()
    merchants_df.to_csv(DATA_DIR / 'raw' / 'merchants.csv', index=False)
    print(f"      → {len(merchants_df):,} merchants saved")
    
    print("\n[3/4] Generating transactions...")
    transactions_df = generate_transactions(customers_df, merchants_df)
    transactions_df.to_csv(DATA_DIR / 'raw' / 'transactions.csv', index=False)
    print(f"      → {len(transactions_df):,} transactions saved")
    print(f"      → Fraud rate: {transactions_df['is_fraud'].mean()*100:.2f}%")
    
    print("\n[4/4] Loading to SQLite database...")
    db_path = DATA_DIR / 'finrisk.db'
    load_to_sqlite(customers_df, merchants_df, transactions_df, db_path)
    
    print(f"\n✅ Done! Database: {db_path}")
    print(f"   Size: {db_path.stat().st_size / 1024 / 1024:.1f} MB")
