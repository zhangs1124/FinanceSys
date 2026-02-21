import os
import asyncio
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

def setup_currencies_table():
    db_url = os.getenv("DATABASE_URL")
    engine = create_engine(db_url)
    
    with engine.connect() as conn:
        print("1. 建立 target_currencies 資料表...")
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS target_currencies (
                code VARCHAR(10) PRIMARY KEY,
                is_active BOOLEAN DEFAULT TRUE,
                description VARCHAR(100),
                created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
            );
        """))
        
        print("2. 寫入預設的高頻貨幣代碼...")
        default_currencies = [
            {"code": "USD", "desc": "美金"},
            {"code": "EUR", "desc": "歐元"},
            {"code": "JPY", "desc": "日幣"},
            {"code": "GBP", "desc": "英鎊"},
            {"code": "AUD", "desc": "澳幣"}
        ]
        
        for curr in default_currencies:
            # 使用 ON CONFLICT 避免重複寫入報錯
            query = text("""
                INSERT INTO target_currencies (code, description)
                VALUES (:code, :desc)
                ON CONFLICT (code) DO NOTHING;
            """)
            conn.execute(query, {"code": curr["code"], "desc": curr["desc"]})
            
        conn.commit()
        print("✅ 設定表初始化完成！")

if __name__ == "__main__":
    setup_currencies_table()
