# 🛡️ FinRisk Analytics Platform

> **A production-grade Financial Risk Management & Fraud Detection Analytics Platform**  
> Built for Data Analyst & Risk Management portfolio showcase

![Python](https://img.shields.io/badge/Python-3.11+-blue) 
![Streamlit](https://img.shields.io/badge/Streamlit-1.35-red)
![XGBoost](https://img.shields.io/badge/XGBoost-2.0-orange)
![SQLite](https://img.shields.io/badge/SQLite-3-green)
![Ollama](https://img.shields.io/badge/AI-Ollama-purple)

---

## 🎯 Project Overview

FinRisk Analytics is a full-stack financial analytics platform that demonstrates real-world skills required for **Data Analyst** and **Risk Management Analyst** positions at banks, FinTechs, and financial institutions.

### What Makes This Portfolio-Worthy?

| Skill Area | Implementation |
|---|---|
| **Advanced SQL** | 15+ queries with Window Functions, CTEs, RFM Analysis |
| **Python Data Science** | Pandas, NumPy, feature engineering (20+ features) |
| **Machine Learning** | XGBoost, Random Forest, Logistic Regression, Isolation Forest |
| **Risk Metrics** | AUC-ROC, KS Statistic, Gini Coefficient, Precision/Recall |
| **Data Visualization** | Interactive Plotly charts, heatmaps, bubble charts |
| **Dashboard Development** | Streamlit multi-page professional web app |
| **AI Integration** | Ollama local LLM chatbot (multilingual) |
| **Database Design** | SQLite with indexes, views, normalization |

---

## 📊 Dataset

**Synthetic Financial Transactions Dataset** (generated using Python):
- **150,000 transactions** with realistic patterns
- **8,000 unique customers** with credit profiles
- **2,000 merchants** across 14 categories
- **~2.3% fraud rate** with realistic fraud patterns
- Features: amount, timestamp, credit score, cross-border flag, merchant category, etc.

> 💡 **Kaggle Integration**: The platform is designed to work with the  
> [Credit Card Fraud Detection 2023](https://www.kaggle.com/datasets/nelgiriyewithana/credit-card-fraud-detection-dataset-2023)  
> dataset. Instructions for Kaggle API download are in `notebooks/01_eda.ipynb`.

---

## 🏗️ Architecture

```
finrisk-analytics/
├── data/
│   ├── raw/              # Raw CSV datasets
│   ├── processed/        # Model outputs, predictions
│   └── finrisk.db        # SQLite database (~80MB)
├── src/
│   ├── etl/
│   │   └── generate_data.py      # Synthetic data generation
│   ├── sql/
│   │   └── advanced_queries.py   # 15+ advanced SQL queries
│   ├── models/
│   │   └── risk_models.py        # ML training pipeline
│   └── chatbot/
│       └── ollama_engine.py      # AI chatbot (Ollama)
├── dashboard/
│   └── app.py                    # Streamlit multi-page app
├── requirements.txt
└── run.sh                        # One-click start script
```

---

## 🚀 Quick Start

### Option 1: One-click (recommended)
```bash
git clone <repo>
cd finrisk-analytics
bash run.sh
```

### Option 2: Manual setup
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Generate dataset
python src/etl/generate_data.py

# 3. Train ML models
python src/models/risk_models.py

# 4. Launch dashboard
streamlit run dashboard/app.py
```

### Enable AI Chatbot
```bash
# Install Ollama (macOS)
brew install ollama

# Start server
ollama serve

# Pull model (in new terminal)
ollama pull llama3.2   # Fast, 2GB
# or
ollama pull mistral    # More powerful, 4GB
```

---

## 📈 Dashboard Features

### 1. 📊 Executive Summary
- Real-time KPIs (total volume, fraud rate, active customers)
- Monthly trend analysis with dual-axis chart
- Fraud distribution by category (donut chart)
- Hour × Day fraud heatmap

### 2. 💳 Transaction Analytics
- Interactive filters (category, amount range, fraud flag)
- Amount distribution histogram (fraud vs legitimate)
- Credit score vs amount scatter plot
- Cross-border transaction analysis

### 3. 🚨 Fraud Detection
- **RFM Segmentation**: Champions, Loyal, At Risk, Hibernating
- Merchant Risk Matrix (bubble chart)
- Customer fraud journey analysis
- Time-series fraud patterns

### 4. 🤖 ML Risk Models
- 4 model comparison: XGBoost ⭐, Random Forest, Logistic Regression, Isolation Forest
- Performance radar chart
- Feature importance (top 15)
- Metrics: AUC-ROC, KS Statistic, Gini Coefficient

### 5. 🎯 Real-Time Risk Scoring
- Interactive transaction form
- Live risk gauge (0–100 score)
- Risk factor breakdown
- Recommended action (Approve/OTP/Block)

### 6. 🗄️ SQL Explorer
- 15 pre-built advanced queries
- Live SQL editor with auto-visualization
- Database schema viewer
- CSV export

### 7. 🧠 AI Chatbot (Ollama)
- **Multilingual**: Vietnamese ↔ English ↔ Any language
- Context-aware about project data and models
- Streaming responses (like ChatGPT)
- Quick prompt buttons

---

## 🔍 SQL Highlights

```sql
-- RFM Analysis with Window Functions
WITH rfm_scores AS (
    SELECT customer_id,
        NTILE(5) OVER (ORDER BY recency_days DESC)  AS r_score,
        NTILE(5) OVER (ORDER BY frequency ASC)      AS f_score,
        NTILE(5) OVER (ORDER BY monetary ASC)       AS m_score
    FROM rfm_raw
)
SELECT rfm_segment, COUNT(*), SUM(monetary) AS total_value
FROM rfm_final GROUP BY rfm_segment;

-- Fraud Velocity Detection (Rapid-fire patterns)
WITH velocity AS (
    SELECT customer_id, transaction_id,
        ROUND((JULIANDAY(timestamp) - JULIANDAY(prev_ts)) * 24 * 60, 1) AS minutes_gap,
        CASE WHEN gap < 5 THEN 1 ELSE 0 END AS is_rapid_tx
    FROM tx_ordered WHERE prev_ts IS NOT NULL
)
SELECT customer_id, COUNT(*) AS rapid_count, SUM(is_fraud) AS fraud_in_rapid
FROM velocity WHERE is_rapid_tx = 1 GROUP BY customer_id;
```

---

## 🤖 ML Model Performance

| Model | AUC-ROC | KS Statistic | Gini |
|---|---|---|---|
| **XGBoost** ⭐ | ~0.97 | ~0.84 | ~0.94 |
| Random Forest | ~0.95 | ~0.79 | ~0.90 |
| Logistic Regression | ~0.87 | ~0.63 | ~0.74 |
| Isolation Forest | ~0.78 | ~0.52 | ~0.56 |

*Actual results may vary based on random seed and data split.*

---

## 📋 Skills Demonstrated

### For Data Analyst Role
✅ Data cleaning & EDA  
✅ Statistical analysis  
✅ Advanced SQL (Window functions, CTEs)  
✅ Data visualization (Plotly, interactive charts)  
✅ Dashboard creation (Streamlit)  
✅ Report generation  

### For Risk Management Role
✅ Fraud detection modeling  
✅ Credit risk scoring (credit score buckets)  
✅ KS Statistic & Gini Coefficient interpretation  
✅ RFM customer segmentation  
✅ Risk factor analysis  
✅ Regulatory metrics (precision, recall trade-offs)  

---

## 🛠️ Tech Stack

- **Language**: Python 3.11+
- **Database**: SQLite + SQLAlchemy
- **ML**: Scikit-learn, XGBoost, Imbalanced-learn
- **Visualization**: Plotly, Matplotlib, Seaborn
- **Dashboard**: Streamlit
- **AI**: Ollama (llama3.2 / mistral)
- **Data**: Pandas, NumPy, Faker

---

*Built as a portfolio project for Data Analyst & Risk Management positions.*
