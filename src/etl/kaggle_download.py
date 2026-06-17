"""
Kaggle Dataset Downloader (Optional)
=====================================
Download the real Credit Card Fraud Detection 2023 dataset from Kaggle.

Prerequisites:
1. pip install kaggle
2. Create ~/.kaggle/kaggle.json with your API token:
   {"username":"YOUR_USERNAME","key":"YOUR_API_KEY"}
   Get token from: https://www.kaggle.com/account -> API section

Usage:
    python src/etl/kaggle_download.py
"""

import subprocess
import sys
import os
import sqlite3
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent.parent
RAW_DIR  = BASE_DIR / 'data' / 'raw'
DB_PATH  = BASE_DIR / 'data' / 'finrisk.db'

DATASET_ID  = "nelgiriyewithana/credit-card-fraud-detection-dataset-2023"
DATASET_URL = "https://www.kaggle.com/datasets/nelgiriyewithana/credit-card-fraud-detection-dataset-2023"


def check_kaggle_setup():
    """Check if Kaggle API is properly configured."""
    kaggle_json = Path.home() / '.kaggle' / 'kaggle.json'
    if not kaggle_json.exists():
        print(f"""
❌ Kaggle API not configured.

Steps to set up:
1. Go to: https://www.kaggle.com/account
2. Scroll to 'API' section → Click 'Create New API Token'
3. This downloads 'kaggle.json'
4. Move it: mv ~/Downloads/kaggle.json ~/.kaggle/kaggle.json
5. Set permissions: chmod 600 ~/.kaggle/kaggle.json
6. Run this script again

Dataset URL: {DATASET_URL}
""")
        return False
    return True


def download_kaggle_dataset():
    """Download the dataset using kaggle CLI."""
    try:
        import kaggle
    except ImportError:
        print("Installing kaggle package...")
        subprocess.run([sys.executable, '-m', 'pip', 'install', 'kaggle'], check=True)
        import kaggle
    
    RAW_DIR.mkdir(exist_ok=True)
    
    print(f"📥 Downloading: {DATASET_ID}")
    print(f"   Destination: {RAW_DIR}")
    print("   (This may take a few minutes for ~150MB...)\n")
    
    os.system(f'kaggle datasets download -d {DATASET_ID} -p {RAW_DIR} --unzip')
    
    # Find downloaded CSV
    csv_files = list(RAW_DIR.glob('*.csv'))
    if not csv_files:
        print("❌ No CSV files found after download.")
        return None
    
    main_csv = csv_files[0]
    print(f"\n✅ Downloaded: {main_csv.name} ({main_csv.stat().st_size / 1024 / 1024:.1f} MB)")
    return main_csv


def process_kaggle_dataset(csv_path: Path) -> pd.DataFrame:
    """Process the Kaggle Credit Card Fraud dataset."""
    print(f"\n🔄 Processing {csv_path.name}...")
    
    df = pd.read_csv(csv_path)
    print(f"  Shape: {df.shape}")
    print(f"  Columns: {list(df.columns)}")
    print(f"  Fraud rate: {df['Class'].mean()*100:.3f}%")
    
    # Rename to match our schema
    col_map = {}
    if 'Class' in df.columns:
        col_map['Class'] = 'is_fraud'
    if 'Amount' in df.columns:
        col_map['Amount'] = 'amount'
    if 'Time' in df.columns:
        col_map['Time'] = 'time_seconds'
    
    df = df.rename(columns=col_map)
    
    # Add derived features
    if 'time_seconds' in df.columns:
        df['hour'] = (df['time_seconds'] // 3600) % 24
        df['is_night'] = ((df['hour'] >= 0) & (df['hour'] < 6)).astype(int)
    
    # Add transaction IDs
    df.insert(0, 'transaction_id', [f'KGL_{i+1:08d}' for i in range(len(df))])
    
    return df


def load_to_sqlite_kaggle(df: pd.DataFrame):
    """Load Kaggle data to SQLite."""
    print(f"\n📦 Loading to SQLite: {DB_PATH}")
    conn = sqlite3.connect(DB_PATH)
    df.to_sql('kaggle_transactions', conn, if_exists='replace', index=False)
    
    cur = conn.cursor()
    cur.execute("CREATE INDEX IF NOT EXISTS idx_kgl_fraud ON kaggle_transactions(is_fraud)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_kgl_amount ON kaggle_transactions(amount)")
    conn.commit()
    conn.close()
    
    print(f"✅ Loaded {len(df):,} Kaggle transactions to DB")


def main():
    print("🏆 Kaggle Dataset Downloader — FinRisk Analytics")
    print("=" * 50)
    
    if not check_kaggle_setup():
        print("\n💡 Alternative: Run 'python src/etl/generate_data.py' to use synthetic data instead.")
        return
    
    csv_path = download_kaggle_dataset()
    if csv_path:
        df = process_kaggle_dataset(csv_path)
        load_to_sqlite_kaggle(df)
        print(f"\n🎉 Done! You can now use the Kaggle dataset in the dashboard.")
        print(f"   Switch to 'kaggle_transactions' table in the SQL Explorer.")


if __name__ == '__main__':
    main()
