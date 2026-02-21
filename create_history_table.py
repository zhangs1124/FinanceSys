import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()
db_url = os.getenv("DATABASE_URL")
engine = create_engine(db_url)

sql = """
CREATE TABLE IF NOT EXISTS fund_nav_history (
    id BIGSERIAL PRIMARY KEY,
    cnyes_id VARCHAR(50) NOT NULL REFERENCES fund_data(cnyes_id) ON DELETE CASCADE,
    price_date DATE NOT NULL,
    nav NUMERIC(15, 4) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL,
    UNIQUE(cnyes_id, price_date)
);
"""

with engine.connect() as conn:
    tr = conn.begin()
    try:
        conn.execute(text(sql))
        tr.commit()
        print("Table 'fund_nav_history' created successfully.")
    except Exception as e:
        tr.rollback()
        print(f"Error creating table: {e}")
