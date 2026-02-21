# ExchangeRateSystem 開發對話紀錄
> 匯出時間：2026-02-21 14:21 (台北時間)
> 對話 ID：6b29ea00-e85a-4424-b020-ced29cf2b63d

---

## 一、專案概要

本次對話完整記錄了 `ExchangeRateSystem` 專案從零到接近完整的開發過程，涵蓋：
- Python 爬蟲服務
- FastAPI 後端 API
- React 前端介面（含多分頁路由、圖表、資料管理後台）
- Supabase 資料庫整合

---

## 二、技術架構

```
ExchangeRateSystem/
├── python_service/             # Python 後端服務
│   ├── main.py                 # FastAPI Web Service
│   ├── scraper_exchange.py     # 匯率爬蟲 (支援年度參數)
│   ├── scraper_fund.py         # 基金爬蟲
│   ├── setup_currency_table.py # 初始化幣別設定表
│   └── .env                    # 環境變數 (含 DATABASE_URL)
├── frontend/                   # React 前端（Vite + TypeScript）
│   ├── src/
│   │   ├── App.tsx             # 路由主程式 (react-router-dom)
│   │   ├── pages/
│   │   │   ├── Dashboard.tsx       # 戰情室首頁
│   │   │   ├── ExchangeRates.tsx   # 匯率走勢分析頁面
│   │   │   ├── Funds.tsx           # 基金淨值分析頁面
│   │   │   └── DataManagement.tsx  # 系統資料管理後台
│   │   ├── lib/
│   │   │   └── supabase.ts     # Supabase 客戶端初始化
│   │   └── index.css           # 全域 CSS (Glassmorphism 暗色主題)
│   └── .env.local              # 前端環境變數
└── .gitignore
```

---

## 三、Supabase 資料表結構

| 資料表名稱 | 說明 |
|----------|------|
| `exchange_rates` | 每日匯率歷史（買入/賣出/現鈔價格） |
| `fund_data` | 基金最新快照（cnyes_id, display_name, nav, ...） |
| `fund_nav_history` | 基金每日淨值歷史（cnyes_id, price_date, nav） |
| `target_currencies` | 爬蟲目標幣別設定表（code, is_active, description） |

---

## 四、環境變數設定

### `python_service/.env`
```env
SUPABASE_URL=https://zhafyqmxrxlyewgirure.supabase.co
SUPABASE_KEY=<anon key>
DATABASE_URL=postgresql://postgres.zhafyqmxrxlyewgirure:<password>@aws-1-ap-southeast-1.pooler.supabase.com:6543/postgres?sslmode=require
ENVIRONMENT=development
PORT=8000
```

### `frontend/.env.local`
```env
VITE_SUPABASE_URL=https://zhafyqmxrxlyewgirure.supabase.co
VITE_SUPABASE_ANON_KEY=<anon key>
VITE_API_URL=http://localhost:8000   # Render 部署時改為後端 URL
```

---

## 五、本地開發啟動方式

```bash
# 1. 啟動前端 (Vite 開發伺服器)
cd ExchangeRateSystem/frontend
npm run dev
# → http://localhost:5173

# 2. 啟動後端 (FastAPI)
cd ExchangeRateSystem/python_service
uv run uvicorn main:app --host 0.0.0.0 --port 8000 --reload
# → http://localhost:8000

# 3. 手動執行爬蟲
uv run python scraper_exchange.py                          # 今年匯率
uv run python scraper_exchange.py --start-year 2024 --end-year 2025  # 歷史回補
uv run python scraper_fund.py                              # 基金資料
```

---

## 六、前端功能頁面一覽

### 1. 營運戰情室 (Dashboard `/`)
- 顯示啟用中的爬蟲幣別清單（可直接點擊切換啟用/停用）
- USD/TWD 即期賣出匯率走勢折線圖（近 30 筆）

### 2. 匯率走勢分析 (`/exchange-rates`)
- 幣別下拉選單（依 `target_currencies` 動態產生）
- 時間範圍切換按鈕：**1M / 3M / 6M / 1Y / 全部**
- Recharts 折線圖（升冪排列，正確顯示走勢）
- 分頁歷史資料表（每頁 15 筆，含即期/現鈔賣出價）

### 3. 基金淨值分析 (`/funds`)
- 基金下拉選單（依 `fund_data.display_name` 動態產生）
- 歷史淨值折線圖（撈取 `fund_nav_history` 近 90 筆）
- 分頁歷史淨值表格

### 4. 系統資料管理 (`/data`)
- **手動資料同步控制**：
  - 匯率爬蟲按鈕（含年度下拉選單，預設今年）
  - 基金爬蟲按鈕
  - 執行後顯示成功/失敗的 in-page 通知訊息
- 幣別設定管理表（顯示啟用狀態、建立時間、操作）

---

## 七、FastAPI 後端 API 端點

| 端點 | 說明 |
|------|------|
| `GET /` | 系統健康檢查 + DB 連線狀態 |
| `GET /health` | 簡易健康確認 |
| `GET /api/sync/exchange?start_year=2026&end_year=2026` | 觸發匯率爬蟲（背景執行） |
| `GET /api/sync/fund` | 觸發基金爬蟲（背景執行） |

---

## 八、關鍵排查記錄

| 問題 | 根本原因 | 解決方案 |
|------|---------|---------|
| 前端 401 錯誤 | Anon Key 中的 `iss` 欄位拼錯 (`subasase` → `supabase`) | 從 Supabase 後台重新複製正確金鑰 |
| 圖表不顯示（只有 loading 轉圈） | Recharts `ResponsiveContainer` height=100% 在無固定外層尺寸時塌陷為 0 | 改為固定 `height={400}` |
| 爬蟲觸發按鈕沒反應 | CORS 中介層寫在 `if __name__ == "__main__"` 裡，uvicorn 啟動時不執行 | 移到 `app = FastAPI(...)` 建立後的頂層 |
| 基金下拉選單為空 | 程式碼使用不存在的欄位 `name`，資料庫實際欄位是 `display_name` | 修正 interface、select 查詢、JSX 三處 |
| 匯率圖表只顯示最近 2 個月 | 查詢寫死 `.limit(60)` | 改用 `.gte('date', fromDate)` 依時間範圍動態篩選 |

---

## 九、Render 部署規劃

| 服務 | Render 類型 | 設定 |
|------|------------|-----|
| 前端 | Static Site | Build: `npm run build`，Publish: `dist`，環境變數: `VITE_API_URL=後端URL` |
| 後端 | Web Service | Start: `uvicorn main:app --host 0.0.0.0 --port $PORT`，工作目錄: `python_service` |
| 匯率排程 | Cron Job | Schedule: `0 9 * * *`，Command: `uv run python scraper_exchange.py` |
| 基金排程 | Cron Job | Schedule: `30 9 * * *`，Command: `uv run python scraper_fund.py` |

> **注意**：部署時記得在前端 Render 設定面板加入 `VITE_SUPABASE_URL`、`VITE_SUPABASE_ANON_KEY`、`VITE_API_URL` 三個環境變數。

---

## 十、已修改過的主要檔案

| 檔案路徑 | 修改摘要 |
|----------|---------|
| `python_service/main.py` | 加 CORS 中介層、新增 /api/sync/ 端點、支援年度參數 |
| `python_service/scraper_exchange.py` | 整合 argparse 支援年度回補、動態從 DB 讀取目標幣別 |
| `python_service/scraper_fund.py` | SQLAlchemy 直連、雙表寫入（fund_data + fund_nav_history） |
| `frontend/src/App.tsx` | 加入 React Router、四個頁面路由、側邊導覽列 |
| `frontend/src/pages/Dashboard.tsx` | 幣別清單、USD 走勢圖 |
| `frontend/src/pages/ExchangeRates.tsx` | 幣別選單、時間範圍按鈕組、Recharts 圖表、分頁表格 |
| `frontend/src/pages/Funds.tsx` | 基金選單、淨值走勢圖、分頁表格 |
| `frontend/src/pages/DataManagement.tsx` | 手動爬蟲觸發控制、年度下拉選單、幣別管理表 |
| `frontend/src/index.css` | 全域暗色 Glassmorphism 主題樣式 |
| `frontend/.env.local` | 新增 VITE_API_URL 環境變數 |
