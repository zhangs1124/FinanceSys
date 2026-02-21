from supabase import create_client, Client

url = "https://zhafyqmxrxlyewgirure.supabase.co"
# 使用 service_role key
key = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdWJhc2FzZSIsInJlZiI6InpoYWZ5cW14cnhseWV3Z2lydXJlIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc3MTQwNTU1OSwiZXhwIjoyMDg2OTgxNTU5fQ.vcDAxT0A7iupORobbT9zl9MS-OWPtHFgQKjTQpQ9Q9I"

print(f"Testing connection to {url}")
try:
    supabase: Client = create_client(url, key)
    res = supabase.table("exchange_rates").select("count", count="exact").execute()
    print("Success!")
    print(res)
except Exception as e:
    print(f"Failed: {e}")
