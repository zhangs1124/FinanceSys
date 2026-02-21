import os
import asyncio
import httpx
from datetime import datetime
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# 載入環境變數
load_dotenv()

class FundScraper:
    def __init__(self):
        self.base_url = "https://fund.api.cnyes.com/fund/api/v1/search/fund"
        self.db_url = os.getenv("DATABASE_URL")
        self.engine = create_engine(self.db_url)
        self.Session = sessionmaker(bind=self.engine)
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        self.fields = "displayNameLocal,cnyesId,nav,priceDate,investmentArea,categoryAbbr,classCurrencyLocal,classCurrency,return1Year,accReturn3Year,accReturn5Year,inceptionDate"

    def convert_unix_timestamp(self, ts):
        if not ts: return None
        return datetime.fromtimestamp(ts).strftime("%Y-%m-%d")

    async def fetch_page(self, page: int):
        params = {
            "order": "priceDate",
            "sort": "desc",
            "page": page,
            "institutional": "0",
            "fields": self.fields
        }
        async with httpx.AsyncClient(headers=self.headers, timeout=30.0) as client:
            print(f"Fetching Fund Data Page {page}...")
            response = await client.get(self.base_url, params=params)
            response.raise_for_status()
            data = response.json()
            return data.get("items", {})

    def parse_fund_data(self, items_data):
        funds = []
        for item in items_data:
            fund = {
                "cnyes_id": item.get("cnyesId"),
                "display_name": item.get("displayNameLocal"),
                "nav": float(item.get("nav")) if item.get("nav") else 0,
                "price_date": self.convert_unix_timestamp(item.get("priceDate")),
                "investment_area": item.get("investmentArea"),
                "category_abbr": item.get("categoryAbbr"),
                "currency": item.get("classCurrency"),
                "return_1year": float(item.get("return1Year")) / 100 if item.get("return1Year") else 0,
                "return_3year": float(item.get("accReturn3Year")) / 100 if item.get("accReturn3Year") else 0,
                "return_5year": float(item.get("accReturn5Year")) / 100 if item.get("accReturn5Year") else 0,
                "inception_date": self.convert_unix_timestamp(item.get("inceptionDate"))
            }
            funds.append(fund)
        return funds

    def save_to_db(self, funds):
        if not funds:
            return
        
        print(f"Saving {len(funds)} funds to Database via Direct Connection...")
        session = self.Session()
        try:
            for fund in funds:
                query = text("""
                    INSERT INTO fund_data (cnyes_id, display_name, nav, price_date, investment_area, category_abbr, currency, return_1year, return_3year, return_5year, inception_date)
                    VALUES (:cnyes_id, :display_name, :nav, :price_date, :investment_area, :category_abbr, :currency, :return_1year, :return_3year, :return_5year, :inception_date)
                    ON CONFLICT (cnyes_id) 
                    DO UPDATE SET 
                        display_name = EXCLUDED.display_name,
                        nav = EXCLUDED.nav,
                        price_date = EXCLUDED.price_date,
                        investment_area = EXCLUDED.investment_area,
                        category_abbr = EXCLUDED.category_abbr,
                        currency = EXCLUDED.currency,
                        return_1year = EXCLUDED.return_1year,
                        return_3year = EXCLUDED.return_3year,
                        return_5year = EXCLUDED.return_5year,
                        updated_at = NOW()
                """)
                session.execute(query, fund)
                
                # 同步寫入歷史淨值表 (fund_nav_history)
                # 使用 ON CONFLICT (cnyes_id, price_date) 避免同一天重複寫入
                query_history = text("""
                    INSERT INTO fund_nav_history (cnyes_id, price_date, nav)
                    VALUES (:cnyes_id, :price_date, :nav)
                    ON CONFLICT (cnyes_id, price_date) 
                    DO UPDATE SET 
                        nav = EXCLUDED.nav,
                        created_at = NOW()
                """)
                session.execute(query_history, {
                    "cnyes_id": fund["cnyes_id"],
                    "price_date": fund["price_date"],
                    "nav": fund["nav"]
                })
                
            session.commit()
            print("Successfully saved funds.")
        except Exception as e:
            session.rollback()
            print(f"Error saving funds to DB: {e}")
            raise
        finally:
            session.close()

    async def run_sync(self, max_pages: int = 5):
        first_page_data = await self.fetch_page(1)
        total_pages = first_page_data.get("last_page", 1)
        pages_to_fetch = min(total_pages, max_pages)
        
        print(f"Starting Fund Sync. Total pages: {total_pages}, Processing: {pages_to_fetch}")
        
        for i in range(1, pages_to_fetch + 1):
            if i == 1:
                items = first_page_data.get("data", [])
            else:
                page_data = await self.fetch_page(i)
                items = page_data.get("data", [])
            
            if not items:
                break
                
            funds = self.parse_fund_data(items)
            self.save_to_db(funds)
            
            if i < pages_to_fetch:
                await asyncio.sleep(0.5)
                
        print("Fund Sync completed.")

if __name__ == "__main__":
    scraper = FundScraper()
    asyncio.run(scraper.run_sync(max_pages=3))
