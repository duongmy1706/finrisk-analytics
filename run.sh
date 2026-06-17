#!/bin/bash
# ========================================================
# FinRisk Analytics Platform — Quick Start Script
# ========================================================
# Usage: bash run.sh

set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

echo ""
echo "🛡️  FinRisk Analytics Platform"
echo "================================"

# 1. Check Python
python3 --version || { echo "❌ Python 3 not found"; exit 1; }

# 2. Create virtual environment if not exists
if [ ! -d ".venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv .venv
fi

# 3. Activate venv
source .venv/bin/activate

# 4. Install dependencies
echo "📥 Installing dependencies..."
pip install -q --upgrade pip
pip install -q -r requirements.txt

# 5. Generate data if not exists
if [ ! -f "data/finrisk.db" ]; then
    echo ""
    echo "🔄 Generating synthetic dataset (150K transactions)..."
    python src/etl/generate_data.py
fi

# 6. Train models if not exists
if [ ! -f "data/processed/model_results.csv" ]; then
    echo ""
    echo "🤖 Training ML models (this takes ~2-3 minutes)..."
    python src/models/risk_models.py
fi

# 7. Check Ollama
echo ""
if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo "✅ Ollama is running"
    MODELS=$(curl -s http://localhost:11434/api/tags | python3 -c "import sys,json; models=json.load(sys.stdin).get('models',[]); print(', '.join([m['name'] for m in models]))" 2>/dev/null || echo "unknown")
    echo "   Available models: $MODELS"
else
    echo "⚠️  Ollama not running. AI chatbot will be limited."
    echo "   To enable AI: run 'ollama serve' in another terminal"
    echo "   Then: ollama pull llama3.2"
fi

# 8. Launch dashboard
echo ""
echo "🚀 Starting FinRisk Analytics Dashboard..."
echo "   URL: http://localhost:8501"
echo "   Press Ctrl+C to stop"
echo ""
streamlit run dashboard/app.py \
    --server.port 8501 \
    --server.headless false \
    --theme.base dark \
    --theme.primaryColor "#3b82f6" \
    --theme.backgroundColor "#0a0e1a" \
    --theme.secondaryBackgroundColor "#0f1628" \
    --theme.textColor "#e2e8f0"
