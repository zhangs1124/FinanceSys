import os
from fastapi import FastAPI
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# 載入環境變數
load_dotenv()

app = FastAPI(title="Exchange Rate & Fund Service (Direct DB)")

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

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
