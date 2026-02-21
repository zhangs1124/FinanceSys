import os
import asyncio
import httpx
from bs4 import BeautifulSoup
from datetime import datetime
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
import time

# 載入環境變數
load_dotenv()

class ExchangeRateScraper:
    def __init__(self):
        self.url = "https://historical.findrate.tw/his.php"
        self.db_url = os.getenv("DATABASE_URL")
        # 初始化 SQLAlchemy Engine
        self.engine = create_engine(self.db_url)
        self.Session = sessionmaker(bind=self.engine)
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }

    async def get_exchange_rates(self, currency_code: str, year: int = None, page: int = 1):
        params = {"c": currency_code.upper()}
        if year:
            params["year"] = year
        if page > 1:
            params["page"] = page

        async with httpx.AsyncClient(headers=self.headers, timeout=30.0) as client:
            print(f"Fetching: {currency_code} {year or 'latest'} Page {page}...")
            response = await client.get(self.url, params=params)
            response.raise_for_status()
            return self.parse_html(response.text, currency_code)

    def parse_html(self, html_content: str, currency_code: str):
        soup = BeautifulSoup(html_content, "html.parser")
        rates = []
        
        table = soup.find("table")
        if not table:
            return rates

        rows = table.find_all("tr")
        for row in rows:
            cols = row.find_all("td")
            if len(cols) >= 5:
                try:
                    date_str = cols[0].get_text(strip=True)
                    datetime.strptime(date_str, "%Y-%m-%d")
                    
                    rate_item = {
                        "date": date_str,
                        "base_currency": currency_code.upper(),
                        "target_currency": "TWD",
                        "cash_buy_rate": float(cols[1].get_text(strip=True)) if cols[1].get_text(strip=True) else None,
                        "cash_sell_rate": float(cols[2].get_text(strip=True)) if cols[2].get_text(strip=True) else None,
                        "spot_buy_rate": float(cols[3].get_text(strip=True)) if cols[3].get_text(strip=True) else None,
                        "spot_sell_rate": float(cols[4].get_text(strip=True)) if cols[4].get_text(strip=True) else None,
                        "data_source": "findrate.tw"
                    }
                    rates.append(rate_item)
                except ValueError:
                    continue
        
        return rates

    def save_to_db(self, rates):
        if not rates:
            return
        
        print(f"Saving {len(rates)} items to Database via Direct Connection...")
        session = self.Session()
        try:
            for rate in rates:
                # 使用 PostgreSQL 的 ON CONFLICT 語法
                query = text("""
                    INSERT INTO exchange_rates (date, base_currency, target_currency, cash_buy_rate, cash_sell_rate, spot_buy_rate, spot_sell_rate, data_source)
                    VALUES (:date, :base_currency, :target_currency, :cash_buy_rate, :cash_sell_rate, :spot_buy_rate, :spot_sell_rate, :data_source)
                    ON CONFLICT (date, base_currency) 
                    DO UPDATE SET 
                        cash_buy_rate = EXCLUDED.cash_buy_rate,
                        cash_sell_rate = EXCLUDED.cash_sell_rate,
                        spot_buy_rate = EXCLUDED.spot_buy_rate,
                        spot_sell_rate = EXCLUDED.spot_sell_rate
                """)
                session.execute(query, rate)
            session.commit()
            print("Successfully saved items.")
        except Exception as e:
            session.rollback()
            print(f"Error saving to DB: {e}")
            raise
        finally:
            session.close()

    def get_active_currencies(self):
        """從資料庫讀取目前所有已啟用的幣別名單"""
        session = self.Session()
        try:
            res = session.execute(text("SELECT code FROM target_currencies WHERE is_active = true"))
            return [row[0] for row in res]
        except Exception as e:
            print(f"查詢設定表失敗: {e}")
            return []
        finally:
            session.close()

    async def run_yearly_sync(self, currency_code: str, year: int):
        page = 1
        all_new_rates = []
        
        while True:
            rates = await self.get_exchange_rates(currency_code, year, page)
            if not rates:
                break
            
            self.save_to_db(rates)
            all_new_rates.extend(rates)
            
            if len(rates) < 30:
                break
                
            page += 1
            await asyncio.sleep(0.5)
            
        print(f"Sync completed for {currency_code} {year}. Total {len(all_new_rates)} items processed.")

if __name__ == "__main__":
    import argparse
    import time
    
    current_year = datetime.now().year
    
    parser = argparse.ArgumentParser(description="Findrate.tw 匯率爬蟲 (支援每日與歷史回補)")
    parser.add_argument("--start-year", type=int, default=current_year, help="起始年份 (預設: 今年)")
    parser.add_argument("--end-year", type=int, default=current_year, help="結束年份 (預設: 今年)")
    args = parser.parse_args()

    scraper = ExchangeRateScraper()
    target_currencies = scraper.get_active_currencies()
    
    if not target_currencies:
        print("資料庫中沒有設定啟用任何幣別！請先至 target_currencies 資料表新增設定。")
    else:
        # 判斷是否為「跨年份歷史回補模式」
        is_history_mode = (args.start_year != args.end_year)
        
        for currency in target_currencies:
            print(f"\n--- 開始處理 {currency} ---")
            
            # 使用迴圈涵蓋起訖年份，若只是日常抓取則只會跑今年一次，逆向跑確保最新資料先抓
            for year in range(args.end_year, args.start_year - 1, -1):
                print(f"-> 正在同步 {year} 年資料...")
                asyncio.run(scraper.run_yearly_sync(currency, year))
                
                # 如果是回補模式，年份之間多等一下避免被封鎖
                if is_history_mode:
                    time.sleep(2)
            
            # 換下一個幣別前等待，回補模式等久一點
            sleep_time = 5 if is_history_mode else 1
            time.sleep(sleep_time)
            
        print("\n🎉 所有幣別同步完成！")
