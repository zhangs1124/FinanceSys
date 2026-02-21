import os
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()

url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_KEY")

print(f"URL: {url}")
print(f"Key Prefix: {key[:10]}...")

try:
    supabase: Client = create_client(url, key)
    # 嘗試讀取資料表結構或空資料以驗證連線
    res = supabase.table("exchange_rates").select("*").limit(1).execute()
    print("Connection Successful!")
    print(res)
except Exception as e:
    print(f"Connection Failed: {e}")
