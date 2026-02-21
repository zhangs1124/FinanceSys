import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()
db_url = os.getenv("DATABASE_URL")
engine = create_engine(db_url)

with engine.connect() as conn:
    print("--- 基金淨值歷史表 (fund_nav_history) 統計 ---")
    
    # 總紀錄數
    res = conn.execute(text("SELECT count(id) FROM fund_nav_history"))
    total_count = res.fetchone()[0]
    print(f"目前累積歷史紀錄數: {total_count}")
    
    # 日期範圍
    res = conn.execute(text("SELECT MIN(price_date), MAX(price_date) FROM fund_nav_history"))
    min_date, max_date = res.fetchone()
    print(f"資料日期範圍: {min_date} 到 {max_date}")
