import os
import httpx
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()
db_url = os.getenv("DATABASE_URL")
engine = create_engine(db_url)

def check_db():
    print("--- 資料庫內容檢查 ---")
    with engine.connect() as conn:
        # 總紀錄數
        res = conn.execute(text("SELECT count(*) FROM fund_data"))
        total_count = res.fetchone()[0]
        # 統計中文幣別
        res = conn.execute(text("SELECT count(*) FROM fund_data WHERE currency ~ '[\\u4e00-\\u9fa5]'"))
        zh_count = res.fetchone()[0]
        # 統計英文幣別
        res = conn.execute(text("SELECT count(*) FROM fund_data WHERE currency IN ('USD', 'EUR', 'TWD', 'JPY', 'GBP', 'AUD', 'HKD', 'CNY')"))
        en_count = res.fetchone()[0]
        
        print(f"總紀錄數: {total_count}")
        print(f"含有中文幣別的紀錄數 (待更新): {zh_count}")
        print(f"已成功更新為英文代碼的紀錄數: {en_count}")
        
        print("\n最近的 5 筆紀錄:")
        res = conn.execute(text("SELECT cnyes_id, display_name, currency, price_date FROM fund_data ORDER BY price_date DESC LIMIT 5"))
        for row in res:
            print(f"ID: {row[0]} | 名稱: {row[1]} | 幣別: {row[2]} | 日期: {row[3]}")

async def fetch_0219_data():
    print("\n--- 嘗試抓取 2026-02-19 的資料 ---")
    url = "https://fund.api.cnyes.com/fund/api/v1/search/fund"
    headers = {"User-Agent": "Mozilla/5.0"}
    
    # 嘗試增加日期過濾參數 (根據經驗這類 API 通常支援 priceDate)
    # 如果不支援，我們就翻頁找
    found = False
    for page in range(50, 150, 10): # 每隔 10 頁跳著找，加快速度
        params = {
            "order": "priceDate",
            "sort": "desc",
            "page": page,
            "institutional": "0",
            "fields": "displayNameLocal,cnyesId,classCurrency,priceDate"
        }
        async with httpx.AsyncClient(headers=headers) as client:
            r = await client.get(url, params=params)
            data = r.json()
            items = data.get("items", {}).get("data", [])
            for item in items:
                from datetime import datetime
                d = datetime.fromtimestamp(item["priceDate"]).strftime("%Y-%m-%d")
                if d == "2026-02-19":
                    print(f"找到 02-19 資料 (第 {page} 頁): {item['displayNameLocal']} | 幣別: {item['classCurrency']}")
                    found = True
                    return item
            print(f"已搜尋至第 {page} 頁 (日期仍為 {d if items else 'N/A'})...")
    if not found:
        print("在搜尋範圍內未找到 02-19 的資料。")

if __name__ == "__main__":
    check_db()
    import asyncio
    asyncio.run(fetch_0219_data())
