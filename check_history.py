import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()
db_url = os.getenv("DATABASE_URL")
engine = create_engine(db_url)

with engine.connect() as conn:
    print("--- 基金淨值歷史表 (fund_nav_history) ---")
    
    # 總紀錄數
    res = conn.execute(text("SELECT count(id) FROM fund_nav_history"))
    total_count = res.fetchone()[0]
    print(f"總歷史紀錄數: {total_count}")
    
    print("\n最近的 5 筆歷史紀錄:")
    res = conn.execute(text("""
        SELECT h.cnyes_id, f.display_name, h.price_date, h.nav, h.created_at
        FROM fund_nav_history h
        JOIN fund_data f ON h.cnyes_id = f.cnyes_id
        ORDER BY h.created_at DESC
        LIMIT 5
    """))
    for row in res:
        print(f"ID: {row[0]:<10} | 名稱: {row[1]:<30} | 日期: {row[2]} | 淨值: {row[3]:>8.4f} | 寫入時間: {row[4]}")
