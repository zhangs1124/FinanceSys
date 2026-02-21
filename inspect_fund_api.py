import httpx
import json

def inspect():
    url = "https://fund.api.cnyes.com/fund/api/v1/search/fund"
    headers = {"User-Agent": "Mozilla/5.0"}
    # 我們不指定 fields，看看 API 預設會給哪些欄位
    params = {
        "order": "priceDate",
        "sort": "desc",
        "page": 1,
        "institutional": "0",
        "fields": "displayNameLocal,classCurrencyLocal,classCurrency"
    }
    
    r = httpx.get(url, params=params, headers=headers)
    data = r.json()
    
    if "items" in data and "data" in data["items"] and len(data["items"]["data"]) > 0:
        first_item = data["items"]["data"][0]
        print("--- 完整欄位清單 (Available Fields) ---")
        print(list(first_item.keys()))
        
        print("\n--- 幣別相關資料範例 (Currency Related) ---")
        for k, v in first_item.items():
            if "currency" in k.lower() or "id" in k.lower():
                print(f"{k}: {v}")
    else:
        print("無法取得資料或資料格式不符")

if __name__ == "__main__":
    inspect()
