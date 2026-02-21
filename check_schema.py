import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()
db_url = os.getenv("DATABASE_URL")
engine = create_engine(db_url)

with engine.connect() as conn:
    print("Columns in exchange_rates:")
    res = conn.execute(text("SELECT column_name FROM information_schema.columns WHERE table_name = 'exchange_rates'"))
    for row in res:
        print(f"- {row[0]}")

    print("\nColumns in fund_data:")
    res = conn.execute(text("SELECT column_name FROM information_schema.columns WHERE table_name = 'fund_data'"))
    for row in res:
        print(f"- {row[0]}")
