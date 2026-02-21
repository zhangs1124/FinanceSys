import os
from fastapi import FastAPI
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# 載入環境變數
load_dotenv()

app = FastAPI(title="Exchange Rate & Fund Service (Direct DB)")

# 允許跨域 (CORS) 設定 — 必須放在 app 建立後，且在 __main__ 之外
# 正式環境請將 allow_origins 改為 Render 前端的 URL
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 資料庫連線設定
db_url = os.getenv("DATABASE_URL")
engine = None
if db_url:
    try:
        engine = create_engine(db_url)
    except Exception as e:
        print(f"Error creating database engine: {e}")

@app.get("/")
async def root():
    db_status = False
    if engine:
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            db_status = True
        except Exception as e:
            print(f"Database connection check failed: {e}")
            
    return {
        "message": "Welcome to Exchange Rate & Fund Service (Direct Connection)",
        "database_connected": db_status,
        "status": "online"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.get("/api/sync/exchange")
async def trigger_exchange_sync(start_year: int = None, end_year: int = None):
    import subprocess
    from datetime import datetime
    current_year = datetime.now().year
    sy = start_year or current_year
    ey = end_year or current_year
    try:
        cmd = ["uv", "run", "python", "scraper_exchange.py",
               "--start-year", str(sy), "--end-year", str(ey)]
        subprocess.Popen(cmd)
        return {"status": "success", "message": f"匯率爬蟲已於背景啟動 ({sy}~{ey} 年)"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.get("/api/sync/fund")
async def trigger_fund_sync():
    import subprocess
    try:
        subprocess.Popen(["uv", "run", "python", "scraper_fund.py"])
        return {"status": "success", "message": "基金爬蟲已於背景啟動"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
