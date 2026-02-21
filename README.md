# ExchangeRateSystem - Python 爬蟲服務

本目錄包含匯率與鉅亨網基金資料的爬蟲服務，採用 FastAPI 架構，並使用 SQLAlchemy 進行 PostgreSQL 直接資料庫連線。

## 1. 環境建置

本專案使用高效能的 [uv](https://github.com/astral-sh/uv) 作為套件管理工具。

### 初始化與安裝套件
請確認目前位於 `python_service` 目錄下：
```powershell
uv sync
# 如果需要新增套件，請使用 uv add <package_name>
```

### 環境變數設定
請確保根目錄存在 `.env` 檔案，並包含以下設定（供 SQLAlchemy 使用）：
```ini
DATABASE_URL=postgresql://帳號:密碼@伺服器位址:6543/postgres?sslmode=require
```

## 2. 爬蟲執行方式

服務使用 `uv run python <腳本名稱>` 進行執行，避免全域環境污染。

### A. 匯率爬蟲 (Historical Exchange Rates)
負責從 `findrate.tw` 抓取歷年匯率，寫入 `exchange_rates` 資料表。
```powershell
uv run python scraper_exchange.py
```
*註：目前程式已支援多幣別，會在執行時動態向 Supabase 資料庫中的 `target_currencies` 表查詢 `is_active = true` 的幣別，並抓取它們在「今年度」的最新資料。適合透過 crontab 每日執行。*

#### 💡 [進階] 歷史匯率舊資料回補
如果您需要回補過去數年 (如 2015-2025) 的大量匯率資料，您無需另外撰寫腳本，只要在執行 `scraper_exchange.py` 時加上 `--start-year` 與 `--end-year` 參數即可。它會自動進入「歷史大回補模式」並延長抓取等待時間以避免封鎖：
```powershell
# 手動指定年份範圍，一次抓回過去五年的資料
uv run python scraper_exchange.py --start-year 2020 --end-year 2024
```

### B. 基金爬蟲 (Fund Data)
負責從鉅亨網 API 抓取基金最新狀態，寫入 `fund_data` 資料表。同時會將當日的淨值寫入 `fund_nav_history` 備份。
```powershell
uv run python scraper_fund.py
```
*註：目前設定為抓取前 3 頁供測試。*

### C. 基金歷史淨值回補 (Fund History)
這是一支輔助腳本，負責根據目前資料庫內的基金名單，嘗試向後搜尋並回補過去一段時間的歷史淨值紀錄到 `fund_nav_history` 中。
```powershell
uv run python scraper_fund_history.py
```
*註：預設回溯 15 天。由於鉅亨網公開 Web API 的限制，部分歷史資料可能無法依此方式完整取得，建議依賴 B 方案的每日定時爬蟲來自然累積資料。*

## 3. 啟動 API 服務

啟動 FastAPI 伺服器進行資料庫連線健康檢查：
```powershell
uv run python main.py
```
* 服務端點： `http://localhost:8000/`
* 健康檢查： `http://localhost:8000/health`


https://github.com/zhangs1124/FinanceSys.git 

