import os
import asyncio
import httpx
from datetime import datetime, timedelta
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

load_dotenv()

class FundHistoryScraper:
    def __init__(self):
        # 這是抓取單一基金歷史淨值的 API 結構
        self.base_url = "https://fund.api.cnyes.com/fund/api/v1/funds/{cnyes_id}/nav"
        self.db_url = os.getenv("DATABASE_URL")
        self.engine = create_engine(self.db_url)
        self.Session = sessionmaker(bind=self.engine)
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }

    def convert_unix_timestamp(self, ts):
        if not ts: return None
        return datetime.fromtimestamp(ts).strftime("%Y-%m-%d")

    def get_fund_list(self):
        """從資料庫取得所有需要回補的基金 ID 清單"""
        session = self.Session()
        try:
            res = session.execute(text("SELECT cnyes_id FROM fund_data"))
            return [row[0] for row in res]
        finally:
            session.close()

    async def fetch_fund_history(self, cnyes_id: str):
        url = self.base_url.format(cnyes_id=cnyes_id)
        async with httpx.AsyncClient(headers=self.headers, timeout=10.0) as client:
            try:
                response = await client.get(url)
                if response.status_code == 200:
                    return response.json().get("items", {}).get("data", [])
            except Exception as e:
                print(f"Error fetching {cnyes_id}: {e}")
        return []

    def save_history_to_db(self, cnyes_id, history_data, target_date_str):
        if not history_data:
            return 0
            
        session = self.Session()
        saved_count = 0
        try:
            for item in history_data:
                # API 回傳結構通常為 [ [timestamp, nav], [timestamp, nav] ] 或 {"priceDate": ts, "nav": nav}
                # 我們需要解析日期
                price_date = None
                nav = None
                
                if isinstance(item, list) and len(item) == 2:
                     price_date = self.convert_unix_timestamp(item[0])
                     nav = item[1]
                elif isinstance(item, dict):
                     price_date = self.convert_unix_timestamp(item.get("priceDate") or item.get("date"))
                     nav = item.get("nav")
                
                if not (price_date and nav):
                    continue
                    
                # 只保留目標日期以後的資料 (例如最近 15 天)
                if price_date < target_date_str:
                    continue
                    
                query_history = text("""
                    INSERT INTO fund_nav_history (cnyes_id, price_date, nav)
                    VALUES (:cnyes_id, :price_date, :nav)
                    ON CONFLICT (cnyes_id, price_date) 
                    DO UPDATE SET 
                        nav = EXCLUDED.nav,
                        created_at = NOW()
                """)
                session.execute(query_history, {
                    "cnyes_id": cnyes_id,
                    "price_date": price_date,
                    "nav": float(nav)
                })
                saved_count += 1
            session.commit()
            return saved_count
        except Exception as e:
            session.rollback()
            return 0
        finally:
            session.close()

    async def run_sync(self, target_days=15):
        fund_list = self.get_fund_list()
        print(f"從資料庫取得 {len(fund_list)} 檔基金準備回補...")
        
        target_date = datetime.now() - timedelta(days=target_days)
        target_date_str = target_date.strftime("%Y-%m-%d")
        print(f"回補目標：{target_date_str} 以後的資料 (過去 {target_days} 天)")
        
        total_saved = 0
        
        # 為了避免 API 負載，我們分批次進行
        for idx, cnyes_id in enumerate(fund_list):
            if idx % 10 == 0:
                 print(f"進度: {idx}/{len(fund_list)}...")
                 
            history_data = await self.fetch_fund_history(cnyes_id)
            saved = self.save_history_to_db(cnyes_id, history_data, target_date_str)
            total_saved += saved
            
            await asyncio.sleep(0.5) # 限速
            
        print(f"回補作業完成！共處理 {total_saved} 筆淨值紀錄。")

if __name__ == "__main__":
    scraper = FundHistoryScraper()
    asyncio.run(scraper.run_sync(target_days=15))
