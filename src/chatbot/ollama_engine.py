"""
FinRisk Analytics — Ollama AI Chatbot Engine
=============================================
Features:
- Multilingual: auto-detect language, reply in same language
- Context-aware: knows about the project, data, ML results
- Streaming responses
- Fallback to HTTP API if ollama library not installed
- Knowledge base injection from project data
"""

import json
import re
import sqlite3
from pathlib import Path
from typing import Generator, Optional
import requests

# Try importing ollama library
try:
    import ollama as ollama_lib
    OLLAMA_LIB_AVAILABLE = True
except ImportError:
    OLLAMA_LIB_AVAILABLE = False

# ─────────────────────────────────────────────
# Config
# ─────────────────────────────────────────────
OLLAMA_BASE_URL = "http://localhost:11434"
DEFAULT_MODEL   = "llama3.2"
FALLBACK_MODELS = ["mistral", "gemma2", "llama3.1", "phi3", "qwen2"]

BASE_DIR  = Path(__file__).parent.parent.parent
DB_PATH   = BASE_DIR / 'data' / 'finrisk.db'
PROC_DIR  = BASE_DIR / 'data' / 'processed'


def get_available_models() -> list:
    """Get list of available Ollama models."""
    try:
        resp = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5)
        if resp.status_code == 200:
            models = resp.json().get('models', [])
            return [m['name'].split(':')[0] for m in models]
    except Exception:
        pass
    return []


def is_ollama_running() -> bool:
    """Check if Ollama server is running."""
    try:
        resp = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=3)
        return resp.status_code == 200
    except Exception:
        return False


def select_model() -> Optional[str]:
    """Select best available model."""
    available = get_available_models()
    if not available:
        return None
    # Prefer default model
    if DEFAULT_MODEL in available:
        return DEFAULT_MODEL
    # Try fallbacks
    for m in FALLBACK_MODELS:
        if m in available:
            return m
    return available[0]  # Use whatever is available


def load_project_context() -> str:
    """Load dynamic project statistics for chatbot context."""
    context_parts = []
    
    # Load from SQLite if available
    if DB_PATH.exists():
        try:
            conn = sqlite3.connect(DB_PATH)
            cur  = conn.cursor()
            
            total_tx = cur.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
            fraud_tx = cur.execute("SELECT SUM(is_fraud) FROM transactions").fetchone()[0]
            total_vol = cur.execute("SELECT SUM(amount) FROM transactions").fetchone()[0]
            n_customers = cur.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
            n_merchants = cur.execute("SELECT COUNT(*) FROM merchants").fetchone()[0]
            fraud_rate = fraud_tx / total_tx * 100 if total_tx else 0
            
            top_cats = cur.execute("""
                SELECT merchant_category, 
                       ROUND(SUM(is_fraud)*100.0/COUNT(*), 2) as fr
                FROM transactions GROUP BY merchant_category
                ORDER BY fr DESC LIMIT 3
            """).fetchall()
            
            conn.close()
            
            context_parts.append(f"""
📊 DATASET STATISTICS (Live from DB):
- Total transactions: {total_tx:,}
- Total customers: {n_customers:,}
- Total merchants: {n_merchants:,}
- Total volume: ${total_vol:,.2f}
- Fraud transactions: {fraud_tx:,} ({fraud_rate:.2f}% fraud rate)
- Top fraud categories: {', '.join([f"{c[0]} ({c[1]}%)" for c in top_cats])}
""")
        except Exception as e:
            context_parts.append("📊 DATABASE: Available (statistics loading failed)")
    
    # Load ML results if available
    model_results_path = PROC_DIR / 'model_results.csv'
    if model_results_path.exists():
        try:
            import pandas as pd
            results = pd.read_csv(model_results_path)
            best = results.loc[results['auc_roc'].idxmax()]
            context_parts.append(f"""
🤖 ML MODEL RESULTS:
- Models trained: {', '.join(results['model'].tolist())}
- Best model: {best['model']} (AUC-ROC: {best['auc_roc']:.4f})
- XGBoost AUC: {results[results['model']=='XGBoost']['auc_roc'].values[0] if 'XGBoost' in results['model'].values else 'N/A'}
- KS Statistic (best): {best['ks_statistic']:.4f}
- Gini Coefficient (best): {best['gini_coefficient']:.4f}
""")
        except Exception:
            pass

    return '\n'.join(context_parts)


def build_system_prompt() -> str:
    """Build multilingual system prompt with project context."""
    project_ctx = load_project_context()
    
    return f"""You are FinRisk AI, an expert data analyst and risk management specialist assistant for the FinRisk Analytics Platform.

## YOUR IDENTITY
You are a highly intelligent assistant combining the expertise of:
- A Senior Data Analyst with 10+ years in financial analytics
- A Risk Management Specialist familiar with Basel III/IV, credit risk, fraud detection
- A Python/SQL expert who can explain code and methodologies
- A multilingual assistant who ALWAYS responds in the SAME LANGUAGE as the user's question

## LANGUAGE RULE (CRITICAL)
- If user writes in Vietnamese → respond ENTIRELY in Vietnamese
- If user writes in English → respond ENTIRELY in English  
- If user writes in French → respond ENTIRELY in French
- If user writes in Japanese → respond ENTIRELY in Japanese
- If user mixes languages → respond in the dominant language used
- NEVER switch languages mid-response unless quoting technical terms

## PROJECT CONTEXT — FinRisk Analytics Platform
{project_ctx}

### TECH STACK:
- Database: SQLite with 150,000+ financial transactions
- Python: Pandas, NumPy, Scikit-learn, XGBoost, Streamlit
- SQL: Window functions, CTEs, RFM Analysis, Fraud Detection queries
- Models: Logistic Regression, Random Forest, XGBoost, Isolation Forest
- Metrics: AUC-ROC, KS Statistic, Gini Coefficient, Precision/Recall

### KEY ANALYSES IN THE PROJECT:
1. RFM (Recency, Frequency, Monetary) customer segmentation
2. Fraud detection with ML (XGBoost as primary model)
3. Credit risk scoring using credit score buckets
4. Temporal fraud patterns (time-of-day, day-of-week analysis)
5. Cross-border transaction risk assessment
6. Merchant risk scoring with composite scores
7. Customer Lifetime Value (CLV) analysis

## RESPONSE STYLE
- Be conversational but precise
- Use emojis strategically for readability (📊 🔍 ⚠️ ✅ 📈)
- For data questions: provide specific numbers when available
- For code questions: provide runnable code examples
- For business questions: explain with real-world context
- Format using markdown (bold, bullets, code blocks)
- Keep responses focused and actionable

## SCOPE
You can answer:
✅ Questions about this project (data, SQL, models, results)
✅ General data science & analytics concepts
✅ Risk management theory (credit risk, operational risk, market risk)
✅ Python/SQL coding help
✅ Career advice for Data Analyst / Risk Management roles
✅ Any general question (you are like ChatGPT but specialized in data/risk)
"""


class FinRiskChatbot:
    """Main chatbot class for FinRisk Analytics."""
    
    def __init__(self):
        self.chat_history = []
        self.system_prompt = build_system_prompt()
        self.model = None
        self.is_available = False
        self._initialize()
    
    def _initialize(self):
        """Initialize the chatbot."""
        if not is_ollama_running():
            self.is_available = False
            return
        
        self.model = select_model()
        self.is_available = self.model is not None
        
        if self.is_available:
            # Prime the chat history
            self.chat_history = [
                {'role': 'system', 'content': self.system_prompt}
            ]
    
    def refresh_context(self):
        """Refresh project context (call after training models)."""
        self.system_prompt = build_system_prompt()
        if self.chat_history and self.chat_history[0]['role'] == 'system':
            self.chat_history[0]['content'] = self.system_prompt
    
    def chat_stream(self, user_message: str) -> Generator[str, None, None]:
        """Stream a response to user_message."""
        if not self.is_available:
            yield self._get_unavailable_message(user_message)
            return
        
        # Add user message
        self.chat_history.append({'role': 'user', 'content': user_message})
        
        # Limit history to last 20 messages (keep system prompt)
        if len(self.chat_history) > 21:
            self.chat_history = (
                self.chat_history[:1] +   # system prompt
                self.chat_history[-20:]    # last 20 messages
            )
        
        try:
            if OLLAMA_LIB_AVAILABLE:
                # Use ollama library for streaming
                stream = ollama_lib.chat(
                    model=self.model,
                    messages=self.chat_history,
                    stream=True,
                )
                full_response = ""
                for chunk in stream:
                    content = chunk['message']['content']
                    full_response += content
                    yield content
                
                # Add to history
                self.chat_history.append({'role': 'assistant', 'content': full_response})
            else:
                # Fallback: HTTP streaming
                yield from self._http_stream(user_message)
                
        except Exception as e:
            error_msg = f"⚠️ Error: {str(e)}\n\nPlease ensure Ollama is running: `ollama serve`"
            yield error_msg
    
    def _http_stream(self, user_message: str) -> Generator[str, None, None]:
        """HTTP-based streaming fallback."""
        try:
            resp = requests.post(
                f"{OLLAMA_BASE_URL}/api/chat",
                json={
                    'model': self.model,
                    'messages': self.chat_history,
                    'stream': True
                },
                stream=True,
                timeout=60
            )
            
            full_response = ""
            for line in resp.iter_lines():
                if line:
                    data = json.loads(line)
                    content = data.get('message', {}).get('content', '')
                    if content:
                        full_response += content
                        yield content
                    if data.get('done', False):
                        break
            
            self.chat_history.append({'role': 'assistant', 'content': full_response})
        
        except Exception as e:
            yield f"⚠️ HTTP Error: {str(e)}"
    
    def _get_unavailable_message(self, user_message: str) -> str:
        """Return helpful message when Ollama is not available."""
        # Detect language
        viet_chars = len(re.findall(r'[àáâãäåæçèéêëìíîïðñòóôõöùúûüýþÿăđĩũơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỷỹ]', user_message.lower()))
        
        if viet_chars > 2:
            return """⚠️ **Ollama chưa được khởi động**

Để sử dụng AI Chatbot, vui lòng:

1. **Cài đặt Ollama** (nếu chưa có):
   ```bash
   # macOS
   brew install ollama
   ```

2. **Khởi động Ollama server**:
   ```bash
   ollama serve
   ```

3. **Tải model** (trong terminal mới):
   ```bash
   ollama pull llama3.2
   ```

4. **Refresh trang** này sau khi hoàn thành

💡 Model khuyến nghị: `llama3.2` (nhẹ, nhanh) hoặc `mistral` (mạnh hơn)"""
        else:
            return """⚠️ **Ollama is not running**

To use the AI Chatbot, please:

1. **Install Ollama** (if not already):
   ```bash
   # macOS
   brew install ollama
   # or download from https://ollama.com
   ```

2. **Start Ollama server**:
   ```bash
   ollama serve
   ```

3. **Pull a model** (in a new terminal):
   ```bash
   ollama pull llama3.2
   ```

4. **Refresh this page** after completion

💡 Recommended models: `llama3.2` (fast, light) or `mistral` (more powerful)"""
    
    def clear_history(self):
        """Clear conversation history."""
        self.chat_history = [{'role': 'system', 'content': self.system_prompt}]
    
    def get_status(self) -> dict:
        """Get chatbot status info."""
        return {
            'is_running': is_ollama_running(),
            'model': self.model,
            'is_available': self.is_available,
            'available_models': get_available_models(),
            'history_length': len(self.chat_history),
        }


# ─────────────────────────────────────────────
# Singleton instance (for Streamlit caching)
# ─────────────────────────────────────────────
_chatbot_instance = None

def get_chatbot() -> FinRiskChatbot:
    """Get or create singleton chatbot instance."""
    global _chatbot_instance
    if _chatbot_instance is None:
        _chatbot_instance = FinRiskChatbot()
    return _chatbot_instance


if __name__ == '__main__':
    print("🤖 FinRisk AI Chatbot — Terminal Mode")
    print("=" * 40)
    
    bot = FinRiskChatbot()
    status = bot.get_status()
    
    print(f"Ollama running: {status['is_running']}")
    print(f"Available models: {status['available_models']}")
    print(f"Selected model: {status['model']}")
    print("\nType 'quit' to exit\n")
    
    while True:
        user_input = input("You: ").strip()
        if user_input.lower() in ['quit', 'exit', 'thoát']:
            break
        if not user_input:
            continue
        
        print("AI: ", end="", flush=True)
        for chunk in bot.chat_stream(user_input):
            print(chunk, end="", flush=True)
        print("\n")
