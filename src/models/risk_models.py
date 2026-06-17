"""
FinRisk Analytics — Machine Learning Risk Models
=================================================
Models:
1. Logistic Regression (baseline)
2. Random Forest
3. XGBoost (primary)
4. Isolation Forest (unsupervised anomaly detection)

Metrics: AUC-ROC, KS Statistic, Gini Coefficient, Precision, Recall, F1
"""

import numpy as np
import pandas as pd
import sqlite3
import json
import warnings
from pathlib import Path
from datetime import datetime

from sklearn.model_selection import train_test_split, StratifiedKFold
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.metrics import (
    roc_auc_score, classification_report, confusion_matrix,
    precision_recall_curve, average_precision_score,
    roc_curve
)
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
import xgboost as xgb
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline as ImbPipeline

warnings.filterwarnings('ignore')


# ─────────────────────────────────────────────
# Feature Engineering
# ─────────────────────────────────────────────
FEATURE_COLS = [
    'amount', 'hour', 'day_of_week', 'month', 'quarter',
    'is_night', 'is_weekend', 'is_online', 'is_cross_border',
    'customer_age', 'credit_score', 'credit_limit', 'annual_income',
    'credit_utilization', 'amount_vs_avg', 'distance_km',
    'account_age_days', 'tx_count_24h', 'amt_24h_total',
]

CAT_FEATURES = ['merchant_category', 'risk_tier', 'customer_country']
TARGET_COL   = 'is_fraud'


def load_data(db_path: Path) -> pd.DataFrame:
    """Load transaction data from SQLite."""
    conn = sqlite3.connect(db_path)
    df = pd.read_sql_query(
        "SELECT * FROM transactions ORDER BY timestamp", conn
    )
    conn.close()
    print(f"  Loaded {len(df):,} transactions from DB")
    print(f"  Fraud rate: {df['is_fraud'].mean()*100:.2f}%")
    return df


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create additional ML features."""
    df = df.copy()
    
    # Encode categorical features
    le = LabelEncoder()
    df['category_enc']        = le.fit_transform(df['merchant_category'].fillna('unknown'))
    df['risk_tier_enc']       = le.fit_transform(df['risk_tier'].fillna('unknown'))
    df['customer_country_enc']= le.fit_transform(df['customer_country'].fillna('unknown'))
    
    # Interaction features
    df['amount_x_night']      = df['amount'] * df['is_night']
    df['amount_x_online']     = df['amount'] * df['is_online']
    df['amount_x_cross']      = df['amount'] * df['is_cross_border']
    df['score_x_util']        = df['credit_score'] * df['credit_utilization']
    df['high_amount_flag']    = (df['amount'] > df['amount'].quantile(0.95)).astype(int)
    df['micro_amount_flag']   = (df['amount'] < 10).astype(int)
    
    return df


def compute_metrics(y_true, y_pred, y_prob, model_name: str) -> dict:
    """Compute comprehensive risk model metrics."""
    auc = roc_auc_score(y_true, y_prob)
    ap  = average_precision_score(y_true, y_prob)
    
    # KS Statistic
    fpr, tpr, thresholds = roc_curve(y_true, y_prob)
    ks_stat = max(tpr - fpr)
    
    # Gini coefficient
    gini = 2 * auc - 1
    
    # Classification report
    report = classification_report(y_true, y_pred, output_dict=True)
    
    # Confusion matrix
    cm = confusion_matrix(y_true, y_pred)
    tn, fp, fn, tp = cm.ravel()
    
    return {
        'model': model_name,
        'auc_roc': round(auc, 4),
        'avg_precision': round(ap, 4),
        'ks_statistic': round(ks_stat, 4),
        'gini_coefficient': round(gini, 4),
        'precision': round(report['1']['precision'], 4),
        'recall': round(report['1']['recall'], 4),
        'f1_score': round(report['1']['f1-score'], 4),
        'true_positives': int(tp),
        'false_positives': int(fp),
        'true_negatives': int(tn),
        'false_negatives': int(fn),
        'fraud_captured_pct': round(tp / (tp + fn) * 100, 2),
        'false_alarm_rate': round(fp / (fp + tn) * 100, 2),
    }


def train_all_models(db_path: Path, output_dir: Path):
    """Train all models and return results."""
    output_dir.mkdir(exist_ok=True)
    
    print("\n🔬 Loading and preparing data...")
    df = load_data(db_path)
    df = engineer_features(df)
    
    # Build feature matrix
    feature_cols = FEATURE_COLS + [
        'category_enc', 'risk_tier_enc', 'customer_country_enc',
        'amount_x_night', 'amount_x_online', 'amount_x_cross',
        'score_x_util', 'high_amount_flag', 'micro_amount_flag',
    ]
    
    X = df[feature_cols].fillna(0)
    y = df[TARGET_COL]
    
    print(f"  Features: {X.shape[1]}")
    print(f"  Positive class (fraud): {y.sum():,} ({y.mean()*100:.2f}%)")
    
    # Train/test split (time-based)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    results = []
    all_probs = {}

    # ─────────────────────────────────────────────
    # Model 1: Logistic Regression (Baseline)
    # ─────────────────────────────────────────────
    print("\n[1/4] Training Logistic Regression...")
    lr_pipe = ImbPipeline([
        ('smote', SMOTE(random_state=42)),
        ('scaler', StandardScaler()),
        ('model', LogisticRegression(max_iter=1000, random_state=42, class_weight='balanced'))
    ])
    lr_pipe.fit(X_train, y_train)
    lr_prob = lr_pipe.predict_proba(X_test)[:, 1]
    lr_pred = (lr_prob >= 0.5).astype(int)
    lr_metrics = compute_metrics(y_test, lr_pred, lr_prob, 'Logistic Regression')
    results.append(lr_metrics)
    all_probs['Logistic Regression'] = lr_prob
    print(f"   AUC-ROC: {lr_metrics['auc_roc']:.4f} | KS: {lr_metrics['ks_statistic']:.4f}")

    # ─────────────────────────────────────────────
    # Model 2: Random Forest
    # ─────────────────────────────────────────────
    print("\n[2/4] Training Random Forest...")
    rf_model = RandomForestClassifier(
        n_estimators=200, max_depth=12, min_samples_leaf=5,
        class_weight='balanced', random_state=42, n_jobs=-1
    )
    rf_model.fit(X_train, y_train)
    rf_prob = rf_model.predict_proba(X_test)[:, 1]
    rf_pred = (rf_prob >= 0.5).astype(int)
    rf_metrics = compute_metrics(y_test, rf_pred, rf_prob, 'Random Forest')
    results.append(rf_metrics)
    all_probs['Random Forest'] = rf_prob
    print(f"   AUC-ROC: {rf_metrics['auc_roc']:.4f} | KS: {rf_metrics['ks_statistic']:.4f}")

    # ─────────────────────────────────────────────
    # Model 3: XGBoost (Primary Model)
    # ─────────────────────────────────────────────
    print("\n[3/4] Training XGBoost...")
    scale_pos = (y_train == 0).sum() / (y_train == 1).sum()
    xgb_model = xgb.XGBClassifier(
        n_estimators=500, learning_rate=0.05, max_depth=7,
        subsample=0.8, colsample_bytree=0.8,
        scale_pos_weight=scale_pos,
        eval_metric='auc', random_state=42,
        use_label_encoder=False, verbosity=0, n_jobs=-1
    )
    xgb_model.fit(
        X_train, y_train,
        eval_set=[(X_test, y_test)],
        verbose=False
    )
    xgb_prob = xgb_model.predict_proba(X_test)[:, 1]
    xgb_pred = (xgb_prob >= 0.5).astype(int)
    xgb_metrics = compute_metrics(y_test, xgb_pred, xgb_prob, 'XGBoost')
    results.append(xgb_metrics)
    all_probs['XGBoost'] = xgb_prob
    print(f"   AUC-ROC: {xgb_metrics['auc_roc']:.4f} | KS: {xgb_metrics['ks_statistic']:.4f}")

    # Feature importance
    feat_importance = pd.DataFrame({
        'feature': feature_cols,
        'importance': xgb_model.feature_importances_
    }).sort_values('importance', ascending=False)
    feat_importance.to_csv(output_dir / 'xgb_feature_importance.csv', index=False)

    # ─────────────────────────────────────────────
    # Model 4: Isolation Forest (Anomaly Detection)
    # ─────────────────────────────────────────────
    print("\n[4/4] Training Isolation Forest (Anomaly Detection)...")
    iso = IsolationForest(
        n_estimators=200, contamination=0.023,
        max_samples='auto', random_state=42, n_jobs=-1
    )
    iso.fit(X_train)
    iso_score = -iso.score_samples(X_test)       # Higher = more anomalous
    iso_score_norm = (iso_score - iso_score.min()) / (iso_score.max() - iso_score.min())
    iso_pred  = (iso.predict(X_test) == -1).astype(int)
    iso_metrics = compute_metrics(y_test, iso_pred, iso_score_norm, 'Isolation Forest')
    results.append(iso_metrics)
    all_probs['Isolation Forest'] = iso_score_norm
    print(f"   AUC-ROC: {iso_metrics['auc_roc']:.4f} | KS: {iso_metrics['ks_statistic']:.4f}")

    # ─────────────────────────────────────────────
    # Save results
    # ─────────────────────────────────────────────
    results_df = pd.DataFrame(results)
    results_df.to_csv(output_dir / 'model_results.csv', index=False)
    
    # Save test predictions
    preds_df = pd.DataFrame({
        'y_true': y_test.values,
        'xgb_prob': xgb_prob,
        'rf_prob': rf_prob,
        'lr_prob': lr_prob,
        'iso_prob': iso_score_norm,
    })
    preds_df.to_csv(output_dir / 'test_predictions.csv', index=False)
    
    # Save feature importance
    feat_importance.to_csv(output_dir / 'feature_importance.csv', index=False)
    
    # Save ROC data for charts
    roc_data = {}
    for name, prob in all_probs.items():
        fpr, tpr, _ = roc_curve(y_test, prob)
        roc_data[name] = {
            'fpr': fpr.tolist(),
            'tpr': tpr.tolist(),
            'auc': roc_auc_score(y_test, prob)
        }
    with open(output_dir / 'roc_data.json', 'w') as f:
        json.dump(roc_data, f)
    
    print(f"\n✅ All models trained. Results saved to {output_dir}")
    print("\n" + "="*50)
    print("MODEL COMPARISON:")
    print(results_df[['model', 'auc_roc', 'ks_statistic', 'gini_coefficient',
                       'precision', 'recall', 'f1_score']].to_string(index=False))
    
    return results_df, all_probs, feat_importance


if __name__ == '__main__':
    BASE_DIR = Path(__file__).parent.parent.parent
    DB_PATH  = BASE_DIR / 'data' / 'finrisk.db'
    OUT_DIR  = BASE_DIR / 'data' / 'processed'
    
    if not DB_PATH.exists():
        print("❌ Database not found. Run: python src/etl/generate_data.py")
        exit(1)
    
    train_all_models(DB_PATH, OUT_DIR)
