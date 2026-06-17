"""
FinRisk Analytics — Unit Tests
"""
import pytest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))


class TestDataGeneration:
    def test_generate_customers(self):
        from etl.generate_data import generate_customers
        df = generate_customers(n=100)
        assert len(df) == 100
        assert 'customer_id' in df.columns
        assert 'credit_score' in df.columns
        assert df['credit_score'].between(300, 850).all()
        assert df['age'].between(18, 85).all()

    def test_generate_merchants(self):
        from etl.generate_data import generate_merchants
        df = generate_merchants(n=50)
        assert len(df) == 50
        assert 'merchant_id' in df.columns
        assert 'category' in df.columns

    def test_generate_transactions(self):
        from etl.generate_data import generate_customers, generate_merchants, generate_transactions
        customers = generate_customers(n=100)
        merchants = generate_merchants(n=20)
        transactions = generate_transactions(customers, merchants, n=500)
        assert len(transactions) == 500
        assert 'is_fraud' in transactions.columns
        assert 'amount' in transactions.columns
        assert transactions['amount'].gt(0).all()


class TestSQLQueries:
    @pytest.fixture
    def db_conn(self, tmp_path):
        import sqlite3
        from etl.generate_data import generate_customers, generate_merchants, generate_transactions, load_to_sqlite
        
        customers = generate_customers(n=200)
        merchants = generate_merchants(n=50)
        transactions = generate_transactions(customers, merchants, n=1000)
        
        db_path = tmp_path / 'test.db'
        load_to_sqlite(customers, merchants, transactions, db_path)
        
        conn = sqlite3.connect(str(db_path))
        yield conn
        conn.close()

    def test_kpi_query(self, db_conn):
        import pandas as pd
        df = pd.read_sql_query(
            "SELECT COUNT(*) AS total, SUM(is_fraud) AS fraud_total FROM transactions",
            db_conn
        )
        assert df.iloc[0]['total'] == 1000

    def test_rfm_query(self, db_conn):
        import pandas as pd
        from sql.advanced_queries import QUERIES
        df = pd.read_sql_query(QUERIES['02_rfm_analysis'], db_conn)
        assert len(df) > 0
        assert 'rfm_segment' in df.columns


class TestChatbotEngine:
    def test_system_prompt_generation(self):
        from chatbot.ollama_engine import build_system_prompt
        prompt = build_system_prompt()
        assert 'FinRisk AI' in prompt
        assert 'Vietnamese' in prompt
        assert 'multilingual' in prompt.lower() or 'language' in prompt.lower()

    def test_ollama_status_check(self):
        from chatbot.ollama_engine import is_ollama_running
        # Should return bool regardless of whether Ollama is running
        result = is_ollama_running()
        assert isinstance(result, bool)

    def test_unavailable_message_vietnamese(self):
        from chatbot.ollama_engine import FinRiskChatbot
        bot = FinRiskChatbot()
        msg = bot._get_unavailable_message("Xin chào, bạn có thể giúp tôi không?")
        assert 'ollama' in msg.lower() or 'Ollama' in msg


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
